from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from app.db import get_db
from app.schemas import AwariaNowa, ZamkniecieSerwisu
from app.security import wymagaj_roli

PRACOWNIK = wymagaj_roli("pracownik", "wlasciciel")

router = APIRouter(
    prefix = "/serwis",
    tags = ["Serwis"],
    dependencies = [Depends(PRACOWNIK)],
)

SELECT_SERWIS = (
    "SELECT sv.id_serwisu, sv.id_sprzetu, s.nazwa AS sprzet, sv.data_zgloszenia, "
    "sv.opis_usterki, sv.data_naprawy, sv.koszt_naprawy, sv.status "
    "FROM serwis sv JOIN sprzet s ON s.id_sprzetu = sv.id_sprzetu"
)


@router.get("")
def lista_zgloszen(
    status: Optional[Literal["zgloszony", "w_naprawie", "naprawiony", "nienaprawialny"]] = None,
    db = Depends(get_db),
):
    zapytanie = SELECT_SERWIS + " WHERE sv.is_active"
    parametry = {}
    if status:
        zapytanie += " AND sv.status = :status"
        parametry["status"] = status
    zapytanie += " ORDER BY sv.data_zgloszenia DESC, sv.id_serwisu DESC"
    return [dict(w) for w in db.execute(text(zapytanie), parametry).mappings()]


@router.get("/sprzet/{id_sprzetu}")
def historia_serwisowa(id_sprzetu: int, db = Depends(get_db)):
    istnieje = db.execute(
        text("SELECT 1 FROM sprzet WHERE id_sprzetu = :id"), {"id": id_sprzetu}
    ).first()
    if istnieje is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono sprzetu")

    wynik = db.execute(
        text(
            SELECT_SERWIS
            + " WHERE sv.id_sprzetu = :id AND sv.is_active ORDER BY sv.data_zgloszenia DESC"
        ),
        {"id": id_sprzetu},
    )
    return [dict(w) for w in wynik.mappings()]


@router.post("", status_code = 201)
def zglos_awarie(awaria: AwariaNowa, uzytkownik = Depends(PRACOWNIK), db = Depends(get_db)):
    sprzet = db.execute(
        text(
            "SELECT id_sprzetu, nazwa FROM sprzet "
            "WHERE id_sprzetu = :id AND is_active FOR UPDATE"
        ),
        {"id": awaria.id_sprzetu},
    ).mappings().first()
    if sprzet is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono sprzetu")

    id_serwisu = db.execute(
        text(
            "INSERT INTO serwis (id_sprzetu, id_zglaszajacego, opis_usterki) "
            "VALUES (:sprzet, :uzytkownik, :opis) RETURNING id_serwisu"
        ),
        {
            "sprzet": awaria.id_sprzetu,
            "uzytkownik": uzytkownik["id_uzytkownika"],
            "opis": awaria.opis_usterki,
        },
    ).scalar()

    db.execute(
        text("UPDATE sprzet SET stan_techniczny = 'uszkodzony' WHERE id_sprzetu = :id"),
        {"id": awaria.id_sprzetu},
    )

    wypozyczone = db.execute(
        text(
            "SELECT w.id_wypozyczenia, k.nazwa AS klient "
            "FROM pozycja_wypozyczenia p "
            "JOIN wypozyczenie w ON w.id_wypozyczenia = p.id_wypozyczenia "
            "JOIN klient k ON k.id_klienta = w.id_klienta "
            "WHERE p.id_sprzetu = :id AND w.status = 'aktywne'"
        ),
        {"id": awaria.id_sprzetu},
    ).mappings().first()

    ostrzezenie = None
    if wypozyczone:
        ostrzezenie = (
            f"Urzadzenie jest teraz wypozyczone (wypozyczenie nr {wypozyczone['id_wypozyczenia']}, "
            f"klient: {wypozyczone['klient']}). Skontaktuj sie z klientem."
        )

    return {
        "id_serwisu": id_serwisu,
        "id_sprzetu": awaria.id_sprzetu,
        "status": "zgloszony",
        "ostrzezenie": ostrzezenie,
    }


@router.patch("/{id_serwisu}/zakoncz")
def zakoncz_naprawe(id_serwisu: int, dane: ZamkniecieSerwisu, db = Depends(get_db)):
    wpis = db.execute(
        text(
            "SELECT id_serwisu, id_sprzetu, status, data_zgloszenia FROM serwis "
            "WHERE id_serwisu = :id AND is_active FOR UPDATE"
        ),
        {"id": id_serwisu},
    ).mappings().first()
    if wpis is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono zgloszenia serwisowego")
    if wpis["status"] not in ("zgloszony", "w_naprawie"):
        raise HTTPException(status_code = 409, detail = "To zgloszenie jest juz zamkniete")
    if dane.data_naprawy is not None and dane.data_naprawy < wpis["data_zgloszenia"]:
        raise HTTPException(
            status_code = 422,
            detail = "Data naprawy nie moze byc wczesniejsza niz data zgloszenia",
        )

    db.execute(
        text(
            "UPDATE serwis SET status = :status, data_naprawy = :data, koszt_naprawy = :koszt "
            "WHERE id_serwisu = :id"
        ),
        {
            "status": dane.status,
            "data": dane.data_naprawy,
            "koszt": dane.koszt_naprawy,
            "id": id_serwisu,
        },
    )

    if dane.status == "naprawiony":
        db.execute(
            text(
                "UPDATE sprzet SET stan_techniczny = 'dobry' "
                "WHERE id_sprzetu = :sprzet AND NOT EXISTS ("
                "  SELECT 1 FROM serwis "
                "  WHERE id_sprzetu = :sprzet AND status IN ('zgloszony', 'w_naprawie'))"
            ),
            {"sprzet": wpis["id_sprzetu"]},
        )

    wynik = db.execute(
        text(SELECT_SERWIS + " WHERE sv.id_serwisu = :id"), {"id": id_serwisu}
    ).mappings().first()
    return dict(wynik)