from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.db import get_db
from app.schemas import KategoriaNowa
from app.security import wymagaj_roli

router = APIRouter(
    prefix = "/kategorie",
    tags = ["Kategorie sprzętu"],
    dependencies = [Depends(wymagaj_roli("pracownik", "wlasciciel"))],
)

@router.get("")
def lista_kategorii(db = Depends(get_db)):
    wynik = db.execute(text(
        "SELECT id_kategorii, nazwa FROM kategoria_sprzetu WHERE is_active ORDER BY nazwa"
    ))
    return [dict(w) for w in wynik.mappings()]

@router.post("", status_code = 201)
def dodaj_kategorie(kategoria: KategoriaNowa, db = Depends(get_db)):
    try:
        wiersz = db.execute(
            text("INSERT INTO kategoria_sprzetu (nazwa) VALUES (:nazwa) RETURNING id_kategorii, nazwa"),
            kategoria.model_dump(),
        ).mappings().first()
    except IntegrityError:
        raise HTTPException(status_code = 409, detail = "Kategoria o takiej nazwie juz istnieje")
    return dict(wiersz)

@router.patch("/{id_kategorii}")
def zmien_nazwe_kategorii(id_kategorii: int, kategoria: KategoriaNowa, db = Depends(get_db)):
    try:
        wiersz = db.execute(
            text(
                "UPDATE kategoria_sprzetu SET nazwa = :nazwa "
                "WHERE id_kategorii = :id AND is_active RETURNING id_kategorii, nazwa"
            ),
            {"nazwa": kategoria.nazwa, "id": id_kategorii},
        ).mappings().first()
    except IntegrityError:
        raise HTTPException(status_code = 409, detail = "Kategoria o takiej nazwie juz istnieje")
    if wiersz is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono kategorii")
    return dict(wiersz)

@router.delete("/{id_kategorii}")
def dezaktywuj_kategorie(id_kategorii: int, db = Depends(get_db)):
    uzywana = db.execute(
        text("SELECT 1 FROM sprzet WHERE id_kategorii = :id AND is_active LIMIT 1"),
        #select 1 ... limit 1 tylko sprawdza, nie pobiera danych
        {"id": id_kategorii},
    ).first()
    if uzywana:
        raise HTTPException(status_code = 409, detail = "W tej kategorii jest aktywny sprzet")

    wynik = db.execute(
        text(
            "UPDATE kategoria_sprzetu SET is_active = FALSE "
            "WHERE id_kategorii = :id AND is_active RETURNING id_kategorii"
        ),
        {"id": id_kategorii},
    ).first()
    if wynik is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono kategorii")
    return {"wiadomosc": "Kategoria zostala zdezaktywowana"}