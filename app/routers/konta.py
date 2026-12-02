import secrets
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.db import get_db
from app.schemas import KontoPersonelu, KontoEdycja
from app.security import wymagaj_roli, hashuj_haslo

tylko_admin = wymagaj_roli("administrator")

router = APIRouter(
    prefix = "/konta",
    tags = ["Konta personelu"],
    dependencies = [Depends(tylko_admin)],
)

SELECT_KONTO = (
    "SELECT u.id_uzytkownika, u.login, r.nazwa AS rola, u.is_active "
    "FROM uzytkownik u JOIN rola r ON r.id_roli = u.id_roli"
)

def znajdz_konto(db, id_uzytkownika: int):
    wiersz = db.execute(
        text(SELECT_KONTO + " WHERE u.id_uzytkownika = :id AND r.nazwa <> 'klient'"),
        {"id": id_uzytkownika},
    ).mappings().first()
    if wiersz is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono konta personelu")
    return dict(wiersz)

@router.get("")
def lista_kont(rola: Optional[str] = None, db = Depends(get_db)):
    zapytanie = SELECT_KONTO + " WHERE r.nazwa <> 'klient'"
    parametry = {}
    if rola:
        zapytanie += " AND r.nazwa = :rola"
        parametry["rola"] = rola
    zapytanie += " ORDER BY u.login"
    wynik = db.execute(text(zapytanie), parametry)
    return [dict(w) for w in wynik.mappings()]

@router.post("", status_code = 201)
def utworz_konto(konto: KontoPersonelu, db = Depends(get_db)):
    haslo = secrets.token_urlsafe(8)
    try:
        id_uzytkownika = db.execute(
            text(
                "INSERT INTO uzytkownik (id_roli, login, haslo_hash) "
                "VALUES ((SELECT id_roli FROM rola WHERE nazwa = :rola), :login, :hash) "
                "RETURNING id_uzytkownika"
            ),
            {"rola": konto.rola, "login": konto.login, "hash": hashuj_haslo(haslo)},
        ).scalar()
    except IntegrityError:
        raise HTTPException(status_code = 409, detail = "Ten login jest juz zajety")
    wynik = znajdz_konto(db, id_uzytkownika)
    wynik["haslo_tymczasowe"] = haslo
    wynik["uwaga"] = "Haslo jest pokazane tylko raz. Przekaz je pracownikowi."
    return wynik

@router.patch("/{id_uzytkownika}")
def edytuj_konto(
    id_uzytkownika: int,
    zmiany: KontoEdycja,
    admin = Depends(tylko_admin),
    db = Depends(get_db),
):
    znajdz_konto(db, id_uzytkownika)
    if zmiany.rola is None and zmiany.is_active is None:
        raise HTTPException(status_code = 422, detail = "Podaj nowa role lub status konta")
    if id_uzytkownika == admin["id_uzytkownika"]:
        raise HTTPException(status_code = 400, detail = "Nie mozna zmieniac wlasnego konta")

    if zmiany.rola is not None:
        db.execute(
            text(
                "UPDATE uzytkownik SET id_roli = (SELECT id_roli FROM rola WHERE nazwa = :rola) "
                "WHERE id_uzytkownika = :id"
            ),
            {"rola": zmiany.rola, "id": id_uzytkownika},
        )
    if zmiany.is_active is not None:
        db.execute(
            text("UPDATE uzytkownik SET is_active = :aktywne WHERE id_uzytkownika = :id"),
            {"aktywne": zmiany.is_active, "id": id_uzytkownika},
        )
    return znajdz_konto(db, id_uzytkownika)

@router.delete("/{id_uzytkownika}")
def dezaktywuj_konto(
    id_uzytkownika: int,
    admin = Depends(tylko_admin),
    db = Depends(get_db),
):
    znajdz_konto(db, id_uzytkownika)
    if id_uzytkownika == admin["id_uzytkownika"]:
        raise HTTPException(status_code = 400, detail = "Nie mozna dezaktywowac wlasnego konta")

    db.execute(
        text("UPDATE uzytkownik SET is_active = FALSE WHERE id_uzytkownika = :id"),
        {"id": id_uzytkownika},
    )
    return {"wiadomosc": "Konto zostalo zdezaktywowane"}