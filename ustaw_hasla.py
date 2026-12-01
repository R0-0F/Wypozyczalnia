from sqlalchemy import text
from app.db import engine
from app.security import hashuj_haslo

HASLA = {
    "admin": "admin123",
    "wlasciciel": "wlasciciel123",
    "pracownik1": "pracownik123",
    "pracownik2": "pracownik321",
    "klient1": "klient123",
    "klient2": "klient321",
}

with engine.begin() as conn:
    for login, haslo in HASLA.items():
        conn.execute(
            text("UPDATE uzytkownik SET haslo_hash = :hash WHERE login = :login"),
            {"hash": hashuj_haslo(haslo), "login": login},
        )
        print("Ustawiono haslo dla:", login)