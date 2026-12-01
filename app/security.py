import os
from datetime import datetime, timedelta, timezone
import jwt                                                              #biblioteka tokenow
from argon2 import PasswordHasher                                       #klasa do hashowania
from argon2.exceptions import VerificationError, InvalidHashError       #errory jak bedzie cos zle
from dotenv import load_dotenv
from fastapi import Depends, HTTPException                              #bledy HTTP
from fastapi.security import OAuth2PasswordBearer                       #przycisk Autorize w Swagger
from sqlalchemy import text
from app.db import get_db

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET")                        #klucz z .env
JWT_ALGORITHM = "HS256"                                     #nazwa algorytmu
TOKEN_WAZNOSC_MIN = 60                                      #waznosc tokenu

ph = PasswordHasher()                                       #obiekt do hashowania
oauth2_scheme = OAuth2PasswordBearer(tokenUrl = "/login")   #mechanizm odczytu tokenu, tokenUrl to adres do logowania

def hashuj_haslo(haslo: str) -> str:                        #funkcja przyjmuje haslo: str i zwraca hash -> str
    return ph.hash(haslo)                                   #zwracamy hash hasła

def sprawdz_haslo(haslo: str, hash_z_bazy: str) -> bool:    #bierzemy haslo i hash i sprawdzamy poprawnosc
    try:
        return ph.verify(hash_z_bazy, haslo)                #verify zwraca true gdy haslo pasuje
    except (VerificationError, InvalidHashError):           #bład zwracamy ale jako false
        return False

def utworz_token(id_uzytkownika: int, rola: str) -> str:    #tworzymy token dla uzytkownika z rolą
    wygasa = datetime.now(timezone.utc) + timedelta(minutes = TOKEN_WAZNOSC_MIN)    #wygasniecie to teraz + waznosc (60min)
    dane = {"sub": str(id_uzytkownika), "rola": rola, "exp": wygasa}    #sub = kto, rola i exp (do kiedy)
    return jwt.encode(dane, JWT_SECRET, algorithm = JWT_ALGORITHM)      #jwt.encode podpisuje kluczem i zwraca token string

def aktualny_uzytkownik(token: str = Depends(oauth2_scheme), db = Depends(get_db)):
    #funkcja pomocnicza która w endpointach wymagajacych logowania bedzie przekazywac token
    blad = HTTPException(status_code = 401, detail = "Nieprawidlowy lub wygasly token")
    #zmienna zapierajaca błąd uzywany pozniej
    try:
        dane = jwt.decode(token, JWT_SECRET, algorithms = [JWT_ALGORITHM])
        #sprawdzamy podpis i waznosc tokenu
    except jwt.PyJWTError:
        raise blad 
        #w razie blednego lub wygaslego tokenu jest error

    wiersz = db.execute(text(
        "SELECT u.id_uzytkownika, u.login, r.nazwa AS rola "
        "FROM uzytkownik u JOIN rola r ON r.id_roli = u.id_roli "
        "WHERE u.id_uzytkownika = :id AND u.is_active"
    ), {"id": int(dane["sub"])}).mappings().first()
    #pobieramy uzytkownika z bazy po tokenie. 
    #:id to parametr zapytania - wartosc w slowniku (mapping) a nie w tekscie (wieksze bezpieczenstwo)
    #first() zwraca pierwszy wiersz lub none. 
    #jako iz sprawdzamy is_active() to dezaktywowane konto od razu traci dostep


    if wiersz is None:      #jak nie znajdzie usera do tokena to
        raise blad          #błąd ze zmiennej wyzej
    return dict(wiersz)     #jak sie uda to zwracamy jego dane ze slownika

def wymagaj_roli(*dozwolone):
    #uprzywilejowane role dla danego miejsca zbieramy w liste, np wymagaj_roli("pracownik", "admin")
    def sprawdz(uzytkownik = Depends(aktualny_uzytkownik)): #funkcja sprawdza kto jest zalogowany
        if uzytkownik["rola"] not in dozwolone:             #czy jego rola jest na liscie?
            raise HTTPException(status_code = 403, detail = "Brak uprawnien do tej operacji")
        return uzytkownik
    return sprawdz