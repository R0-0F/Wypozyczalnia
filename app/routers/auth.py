from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import text
from app.db import get_db
from app.schemas import ZmianaHasla
from app.security import sprawdz_haslo, utworz_token, aktualny_uzytkownik, wymagaj_roli,  hashuj_haslo

router = APIRouter(tags = ["Logowanie"])        #grupa endpointów "Logowanie"

@router.post("/login")                          #endpoint "/login"
def login(formularz: OAuth2PasswordRequestForm = Depends(), db = Depends(get_db)):
#standardowy formularz z polami username i password
    wiersz = db.execute(text(                   #szukamy aktywnego użytkownika i jego danych
        "SELECT u.id_uzytkownika, u.haslo_hash, r.nazwa AS rola "
        "FROM uzytkownik u JOIN rola r ON r.id_roli = u.id_roli "
        "WHERE u.login = :login AND u.is_active"
    ), {"login": formularz.username}).mappings().first()

    if wiersz is None or not sprawdz_haslo(formularz.password, wiersz["haslo_hash"]):
    #błąd jeśli nie ma wiersza lub haslo sie nie zgadza
        raise HTTPException(status_code=401, detail="Bledny login lub haslo")

    token = utworz_token(wiersz["id_uzytkownika"], wiersz["rola"])
    return {"access_token": token, "token_type": "bearer"}
    #tworzy i zwraca token w formacie Swaggerowym

@router.get("/ja")
def kim_jestem(uzytkownik = Depends(aktualny_uzytkownik)):
    return uzytkownik
#zwraca dane zalogowane użytkownika

@router.get("/tylko-admin")
def tylko_admin(uzytkownik = Depends(wymagaj_roli("administrator"))):
    return {"wiadomosc": "Masz dostep, " + uzytkownik["login"]}
#ma wymaganą rolę admina

@router.post("/zmien-haslo")
def zmien_haslo(dane: ZmianaHasla, uzytkownik = Depends(aktualny_uzytkownik), db = Depends(get_db)):
    wiersz = db.execute(
        text("SELECT haslo_hash FROM uzytkownik WHERE id_uzytkownika = :id"),
        {"id": uzytkownik["id_uzytkownika"]},
    ).mappings().first()

    if not sprawdz_haslo(dane.stare_haslo, wiersz["haslo_hash"]):
        raise HTTPException(status_code = 400, detail = "Obecne haslo jest nieprawidlowe")

    db.execute(
        text("UPDATE uzytkownik SET haslo_hash = :hash WHERE id_uzytkownika = :id"),
        {"hash": hashuj_haslo(dane.nowe_haslo), "id": uzytkownik["id_uzytkownika"]},
    )
    return {"wiadomosc": "Haslo zostalo zmienione"}