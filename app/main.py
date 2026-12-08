from fastapi import FastAPI, Depends, Request   #fastapi to glowna klasa frameworka na ktorej dzialamy
from fastapi.exceptions import RequestValidationError       #walicacje spójności
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import text             #zwykly text jako pytania sql
from app.db import get_db               #importujemy funkcje z db.py
from app.routers import auth, klienci, kategorie, sprzet, konta, wypozyczenia, serwis, raporty

tagi = [
    {"name": "Logowanie", "description": "Logowanie (token JWT), dane zalogowanego użytkownika, zmiana hasła."},
    {"name": "Klienci", "description": "Zarządzanie klientami i zakładanie im kont. Pracownik, właściciel."},
    {"name": "Kategorie sprzętu", "description": "Słownik kategorii sprzętu. Pracownik, właściciel."},
    {"name": "Sprzęt", "description": "Ewidencja sprzętu i wyszukiwanie dostępnego w terminie. Pracownik, właściciel."},
    {"name": "Konta personelu", "description": "Konta pracowników, właściciela i administratorów. Tylko administrator."},
    {"name": "Wypożyczenia", "description": "Tworzenie, wydawanie, zwroty i anulowanie wypożyczeń. Pracownik, właściciel."},
    {"name": "Serwis", "description": "Zgłoszenia awarii i naprawy. Pracownik, właściciel."},
    {"name": "Raporty i historia", "description": "Historia klienta, zaległe zwroty, rentowność, awaryjność, statystyki kont."},
]

app = FastAPI(
    title = "Wypożyczalnia sprzętu eventowego",
    description = (
        "API systemu zarządzania wypożyczalnią.\n\n"
        "Kliknij **Authorize** i zaloguj się kontem testowym (z README), "
        "żeby odblokować endpointy zależnie od roli."
    ),
    version = "1.0.0",
    openapi_tags = tagi,
)

@app.exception_handler(RequestValidationError)
async def blad_walidacji(request: Request, exc: RequestValidationError):
    bledy = []
    for blad in exc.errors():
        pole = ".".join(str(x) for x in blad["loc"] if x not in ("body", "query", "path"))
        komunikat = blad["msg"].replace("Value error, ", "")
        bledy.append({"pole": pole or "dane", "komunikat": komunikat})
    return JSONResponse(status_code = 422, content = {"detail": "Bledne dane wejsciowe", "bledy": bledy})

@app.exception_handler(IntegrityError)
async def blad_integralnosci(request: Request, exc: IntegrityError):
    return JSONResponse(
        status_code = 409, content = {"detail": "Dane naruszaja ograniczenia bazy (np. duplikat lub brak powiazanego rekordu)"},
    )

@app.exception_handler(SQLAlchemyError)
async def blad_bazy(request: Request, exc: SQLAlchemyError):
    return JSONResponse(status_code = 500, content = {"detail": "Blad bazy danych"})

app.include_router(auth.router)
app.include_router(klienci.router)
app.include_router(kategorie.router)
app.include_router(sprzet.router)
app.include_router(konta.router)
app.include_router(wypozyczenia.router)
app.include_router(serwis.router)
app.include_router(raporty.router)

@app.get("/")                           #get jest pod adresem "/"
def start():                            #funkcja zwraca slownik pythona, zamienianego na JSON, tylko sprawdzenie statusu
    return {"status": "ok", "aplikacja": "Wypozyczalnia sprzetu eventowego"}

@app.get("/zdrowie")                    #endpoint /zdrowie (bazy)
def sprawdz_baze(db = Depends(get_db)): #db to wynik z get_db
    nazwa = db.execute(text("SELECT current_database()")).scalar()
    #wysylamy do bazy zapytanie o jej nazwe, scalarem wyciagajac pojedynczą wartosc w JSONie
    return {"baza": nazwa}