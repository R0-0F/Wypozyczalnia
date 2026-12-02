from fastapi import FastAPI, Depends    #fastapi to glowna klasa frameworka na ktorej dzialamy
from sqlalchemy import text             #zwykly text jako pytania sql
from app.db import get_db               #importujemy funkcje z db.py
from app.routers import auth, klienci

app = FastAPI(                          #tworzy aplikacje
    title = "Wypozyczalnia sprzetu eventowego",
    description = "API systemu zarzadzania wypozyczalnia",
    version = "0.1.0",                  #wypisanie podstawowych 'metadanych'
)

app.include_router(auth.router)
app.include_router(klienci.router)

@app.get("/")                           #get jest pod adresem "/"
def start():                            #funkcja zwraca slownik pythona, zamienianego na JSON, tylko sprawdzenie statusu
    return {"status": "ok", "aplikacja": "Wypozyczalnia sprzetu eventowego"}

@app.get("/zdrowie")                    #endpoint /zdrowie (bazy)
def sprawdz_baze(db = Depends(get_db)): #db to wynik z get_db
    nazwa = db.execute(text("SELECT current_database()")).scalar()
    #wysylamy do bazy zapytanie o jej nazwe, scalarem wyciagajac pojedynczą wartosc w JSONie
    return {"baza": nazwa}

@app.get("/kategorie")                  #FAKTYCZNY ENDPOINT, pobierający dane z tabeli
def lista_kategorii(db = Depends(get_db)):
    wynik = db.execute(text(            #wysyla zapytanie sql
        "SELECT id_kategorii, nazwa FROM kategoria_sprzetu WHERE is_active ORDER BY nazwa"
    ))
    return [dict(wiersz) for wiersz in wynik.mappings()]
    #dla kazdego wiersza, dzieki [] mamy liste skladaną, wiec wynik wiersza jest listą
    #a mapping pozwala potraktowac to jako slownik gdzie nazwa kolumny jest rzutowana na wartosc
