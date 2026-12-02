import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.db import get_db
from app.schemas import KlientNowy, KlientEdycja, KontoKlienta
from app.security import wymagaj_roli, hashuj_haslo

router = APIRouter(
    prefix = "/klienci",    #dodajemy to na poczatek adresu kazdego endpointa
    tags = ["Klienci"],     #nazwa grupy w swaggerze
    dependencies = [Depends(wymagaj_roli("pracownik", "wlasciciel"))]
    #wymagania (jaki dostep musi byc)
)

KOLUMNY = "id_klienta, id_uzytkownika, nazwa, nip, email, telefon, adres"
#lista kolumn jako stała

def znajdz_klienta(db, id_klienta: int):
#szukamy klienta w bazie po id
    wiersz = db.execute(
        text(f"SELECT {KOLUMNY} FROM klient WHERE id_klienta = :id AND is_active"),
        {"id": id_klienta},
        #parametr id (klienta)
    ).mappings().first()
    if wiersz is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono klienta")
    return dict(wiersz)

@router.get("")
def lista_klientow(szukaj: str = "", db = Depends(get_db)):
    wynik = db.execute(
        text(
            f"SELECT {KOLUMNY} FROM klient WHERE is_active "
            "AND (nazwa ILIKE :q OR email ILIKE :q OR telefon ILIKE :q) ORDER BY nazwa"
        ),
        {"q": f"%{szukaj}%"},
    )
    return [dict(w) for w in wynik.mappings()]
    #wyszukujemy po wpisanym parametrze wartosci zblizonych np. 'adam' da "Adam Nowak" i "Adam Kowal"

@router.get("/{id_klienta}")    #nawiasy {} zmieniają to w liczbę
def pobierz_klienta(id_klienta: int, db = Depends(get_db)):
    return znajdz_klienta(db, id_klienta)

@router.post("", status_code = 201)
def dodaj_klienta(klient: KlientNowy, db = Depends(get_db)):    
#KlientNowy daje znac ze dane maja przyjsc w trakcie zapytania i byc zwalidowane
    try:
        wiersz = db.execute(
            text(
                "INSERT INTO klient (nazwa, nip, email, telefon, adres) "
                "VALUES (:nazwa, :nip, :email, :telefon, :adres) "
                f"RETURNING {KOLUMNY}"  #zwraca dany wiersz od razu
            ),
            klient.model_dump(),        #zamiana na slownik pasujący do parametrów
        ).mappings().first()
    except IntegrityError:
        raise HTTPException(status_code = 409, detail = "Klient o takim e-mailu lub NIP juz istnieje")
    return dict(wiersz)

@router.patch("/{id_klienta}")
def edytuj_klienta(id_klienta: int, zmiany: KlientEdycja, db = Depends(get_db)):
    znajdz_klienta(db, id_klienta)
    dane = zmiany.model_dump(exclude_unset = True)      #exclude tylko zmienia 'edytowane' pola
    if not dane:
        raise HTTPException(status_code = 422, detail = "Nie podano zadnych danych do zmiany")
    przypisania = ", ".join(f"{kolumna} = :{kolumna}" for kolumna in dane)
    #zapytanie tworzy sie tylko na podstawie podanych pól
    dane["id"] = id_klienta
    try:
        wiersz = db.execute(
            text(f"UPDATE klient SET {przypisania} WHERE id_klienta = :id RETURNING {KOLUMNY}"),
            dane,
        ).mappings().first()
    except IntegrityError:
        raise HTTPException(status_code = 409, detail = "Podany e-mail lub NIP jest juz zajety")
    return dict(wiersz)

@router.delete("/{id_klienta}")     #w sumie to raczej jest dezaktywacja ale no...
def dezaktywuj_klienta(id_klienta: int, db = Depends(get_db)):
    znajdz_klienta(db, id_klienta)
    db.execute(
        text("UPDATE klient SET is_active = FALSE WHERE id_klienta = :id"),
        {"id": id_klienta},
    )
    return {"wiadomosc": "Klient zostal zdezaktywowany"}

@router.post("/{id_klienta}/konto", status_code = 201)
def utworz_konto_klientowi(id_klienta: int, dane: KontoKlienta, db = Depends(get_db)):
    klient = znajdz_klienta(db, id_klienta)
    if klient["id_uzytkownika"] is not None:
        raise HTTPException(status_code = 409, detail = "Ten klient ma juz konto")

    haslo = secrets.token_urlsafe(8)
    #tworzymy secretem jednorazowe haslo bezpieczne
    try:
        id_uzytkownika = db.execute(
            text(
                "INSERT INTO uzytkownik (id_roli, login, haslo_hash) "
                "VALUES ((SELECT id_roli FROM rola WHERE nazwa = 'klient'), :login, :hash) "
                "RETURNING id_uzytkownika"
            ),
            {"login": dane.login, "hash": hashuj_haslo(haslo)},
        ).scalar()
    except IntegrityError:
        raise HTTPException(status_code = 409, detail = "Ten login jest juz zajety")

    db.execute(
        text("UPDATE klient SET id_uzytkownika = :uz WHERE id_klienta = :id"),
        {"uz": id_uzytkownika, "id": id_klienta},
    )
    return {
        "login": dane.login,
        "haslo_tymczasowe": haslo,
        "uwaga": "Haslo jest pokazane tylko raz. Przekaz je klientowi.",
    }