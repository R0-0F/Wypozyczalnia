from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.db import get_db
from app.schemas import SprzetNowy, SprzetEdycja
from app.security import wymagaj_roli

router = APIRouter(
    prefix = "/sprzet",
    tags = ["Sprzęt"],
    dependencies = [Depends(wymagaj_roli("pracownik", "wlasciciel"))],
)

SELECT_SPRZET = (
    "SELECT s.id_sprzetu, s.id_kategorii, k.nazwa AS kategoria, s.nazwa, s.producent, "
    "s.model, s.numer_seryjny, s.cena_zakupu, s.data_zakupu, s.cena_za_dobe, s.stan_techniczny "
    "FROM sprzet s JOIN kategoria_sprzetu k ON k.id_kategorii = s.id_kategorii"
)

def znajdz_sprzet(db, id_sprzetu: int):
    wiersz = db.execute(
        text(SELECT_SPRZET + " WHERE s.id_sprzetu = :id AND s.is_active"),
        {"id": id_sprzetu},
    ).mappings().first()
    if wiersz is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono sprzetu")
    return dict(wiersz)

def sprawdz_kategorie(db, id_kategorii: int):
    istnieje = db.execute(
        text("SELECT 1 FROM kategoria_sprzetu WHERE id_kategorii = :id AND is_active"),
        {"id": id_kategorii},
    ).first()
    if not istnieje:
        raise HTTPException(status_code = 404, detail = "Nie ma takiej kategorii")

@router.get("")
def lista_sprzetu(szukaj: str = "", id_kategorii: Optional[int] = None, db = Depends(get_db)):
    warunki = ["s.is_active", "(s.nazwa ILIKE :q OR s.numer_seryjny ILIKE :q)"]
    parametry = {"q": f"%{szukaj}%"}
    if id_kategorii is not None:
        warunki.append("s.id_kategorii = :kat")
        parametry["kat"] = id_kategorii
    zapytanie = SELECT_SPRZET + " WHERE " + " AND ".join(warunki) + " ORDER BY k.nazwa, s.nazwa"
    wynik = db.execute(text(zapytanie), parametry)
    return [dict(w) for w in wynik.mappings()]

@router.get("/dostepny")
def sprzet_dostepny(data_od: date, data_do: date, db = Depends(get_db)):
    if data_do < data_od:
        raise HTTPException(status_code = 422, detail = "data_do nie moze byc wczesniejsza niz data_od")
    wynik = db.execute(
        text(
            "SELECT s.id_sprzetu, s.nazwa, k.nazwa AS kategoria, s.cena_za_dobe "
            "FROM sprzet s JOIN kategoria_sprzetu k ON k.id_kategorii = s.id_kategorii "
            "WHERE s.is_active AND s.stan_techniczny <> 'uszkodzony' "
            "AND NOT EXISTS ( "
            "  SELECT 1 FROM pozycja_wypozyczenia p "
            "  JOIN wypozyczenie w ON w.id_wypozyczenia = p.id_wypozyczenia "
            "  WHERE p.id_sprzetu = s.id_sprzetu "
            "    AND w.status IN ('rezerwacja', 'aktywne') "
            "    AND w.data_wydania <= :data_do "
            "    AND (w.status = 'aktywne' OR w.planowana_data_zwrotu >= :data_od)) "
            "AND NOT EXISTS ( "  
            "  SELECT 1 FROM serwis sv "
            "  WHERE sv.id_sprzetu = s.id_sprzetu AND sv.status IN ('zgloszony', 'w_naprawie')) "
            "ORDER BY k.nazwa, s.nazwa "
        ),
        {"data_od": data_od, "data_do": data_do},
    )
    return [dict(w) for w in wynik.mappings()]

@router.get("/{id_sprzetu}")
def pobierz_sprzet(id_sprzetu: int, db=Depends(get_db)):
    return znajdz_sprzet(db, id_sprzetu)

@router.post("", status_code = 201)
def dodaj_sprzet(sprzet: SprzetNowy, db = Depends(get_db)):
    sprawdz_kategorie(db, sprzet.id_kategorii)
    try:
        id_sprzetu = db.execute(
            text(
                "INSERT INTO sprzet (id_kategorii, nazwa, producent, model, numer_seryjny, "
                "cena_zakupu, data_zakupu, cena_za_dobe, stan_techniczny) "
                "VALUES (:id_kategorii, :nazwa, :producent, :model, :numer_seryjny, "
                ":cena_zakupu, :data_zakupu, :cena_za_dobe, :stan_techniczny) "
                "RETURNING id_sprzetu"
            ),
            sprzet.model_dump(),
        ).scalar()
    except IntegrityError:
        raise HTTPException(status_code = 409, detail = "Sprzet o takim numerze seryjnym juz istnieje")
    return znajdz_sprzet(db, id_sprzetu)

@router.patch("/{id_sprzetu}")
def edytuj_sprzet(id_sprzetu: int, zmiany: SprzetEdycja, db = Depends(get_db)):
    znajdz_sprzet(db, id_sprzetu)
    dane = zmiany.model_dump(exclude_unset = True)
    if not dane:
        raise HTTPException(status_code = 422, detail = "Nie podano zadnych danych do zmiany")
    if "id_kategorii" in dane:
        sprawdz_kategorie(db, dane["id_kategorii"])

    przypisania = ", ".join(f"{kolumna} = :{kolumna}" for kolumna in dane)
    dane["id"] = id_sprzetu
    try:
        db.execute(text(f"UPDATE sprzet SET {przypisania} WHERE id_sprzetu = :id"), dane)
    except IntegrityError:
        raise HTTPException(status_code = 409, detail = "Dane naruszaja ograniczenia (np. numer seryjny jest zajety lub pole jest puste)")
    return znajdz_sprzet(db, id_sprzetu)

@router.delete("/{id_sprzetu}")
def wycofaj_sprzet(id_sprzetu: int, db = Depends(get_db)):
    znajdz_sprzet(db, id_sprzetu)
    zajety = db.execute(
        text(
            "SELECT 1 FROM pozycja_wypozyczenia p "
            "JOIN wypozyczenie w ON w.id_wypozyczenia = p.id_wypozyczenia "
            "WHERE p.id_sprzetu = :id AND w.status IN ('rezerwacja', 'aktywne') LIMIT 1"
        ),
        {"id": id_sprzetu},
    ).first()
    if zajety:
        raise HTTPException(status_code = 409, detail = "Sprzet jest w aktywnym wypozyczeniu lub rezerwacji")
    db.execute(text("UPDATE sprzet SET is_active = FALSE WHERE id_sprzetu = :id"), {"id": id_sprzetu})
    return {"wiadomosc": "Sprzet zostal wycofany z uzytku"}