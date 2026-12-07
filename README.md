# Wypożyczalnia sprzętu eventowego

System zarządzania wypożyczalnią sprzętu eventowego: klienci, sprzęt, wypożyczenia, serwis i analityka.
Projekt z przedmiotu Bazy Danych, Etap 3: baza danych i backend.

**Autor:** Szymon Moroz, 284124

## Technologie

- PostgreSQL
- Python 3.11, FastAPI, SQLAlchemy, Pydantic
- Uwierzytelnianie: token JWT, hasła hashowane algorytmem argon2

## Struktura projektu

```
sql/schema.sql     tabele, więzy, indeksy
sql/logic.sql      widoki (przychód, rentowność, historia, zaległe zwroty)
sql/seed.sql       dane testowe (czyści bazę i wczytuje dane od nowa)
app/               aplikacja FastAPI (main, db, security, schemas, routers/)
ustaw_hasla.py     ustawia hasła kont testowych
```

## Uruchomienie

1. Zainstaluj PostgreSQL i utwórz pustą bazę `wypozyczalnia`.
2. Utwórz plik `.env` w głównym folderze:

```
DATABASE_URL = postgresql+psycopg://postgres:HASLO@localhost:5432/wypozyczalnia
JWT_SECRET = dlugi-losowy-ciag-znakow-min-32-znaki
```

3. Środowisko Pythona:

```
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

4. W Query Tool w pgAdmin wykonaj po kolei: `sql/schema.sql`, `sql/logic.sql`, `sql/seed.sql`.
5. Ustaw hasła kont testowych w terminalu: `python ustaw_hasla.py`
6. Uruchom serwer: `uvicorn app.main:app --reload`
7. Dokumentacja i testowanie: http://127.0.0.1:8000/docs

Aby przywrócić dane demonstracyjne, wyczyść obecną bazę, wykonaj ponownie `sql/seed.sql`, a potem `python ustaw_hasla.py`.

## Konta testowe

| Login | Hasło | Rola |
|-------|-------|------|
| admin | admin123 | administrator |
| wlasciciel | wlasciciel123 | właściciel |
| pracownik1, pracownik2 | pracownik123 | pracownik |
| klient1, klient2 | klient123 | klient |

W Swaggerze kliknij **Authorize** i wpisz login oraz hasło.

## Role i uprawnienia

- **klient**: własna historia wypożyczeń
- **pracownik**: klienci, sprzęt, kategorie, wypożyczenia, serwis, zaległe zwroty
- **właściciel**: uprawnienia pracownika oraz raporty rentowności i awaryjności
- **administrator**: konta personelu i statystyki kont

## Główne endpointy

| Metoda i adres | Opis | Rola |
|----------------|------|------|
| POST /login | logowanie, zwraca token | wszyscy |
| POST /zmien-haslo | zmiana własnego hasła | zalogowany |
| GET, POST, PATCH, DELETE /klienci | zarządzanie klientami | pracownik, właściciel |
| POST /klienci/{id}/konto | konto dla klienta, hasło tymczasowe | pracownik, właściciel |
| GET, POST, PATCH, DELETE /sprzet | ewidencja sprzętu | pracownik, właściciel |
| GET /sprzet/dostepny | sprzęt wolny w podanym terminie | pracownik, właściciel |
| GET, POST, PATCH, DELETE /kategorie | kategorie sprzętu | pracownik, właściciel |
| POST /wypozyczenia | wypożyczenie lub rezerwacja (transakcja) | pracownik, właściciel |
| POST /wypozyczenia/{id}/wydaj, /zwrot, /anuluj | wydanie, zwrot, anulowanie | pracownik, właściciel |
| POST /serwis | zgłoszenie awarii | pracownik, właściciel |
| PATCH /serwis/{id}/zakoncz | zakończenie naprawy | pracownik, właściciel |
| GET /moje-wypozyczenia | historia zalogowanego klienta | klient |
| GET /klienci/{id}/historia | historia wskazanego klienta | pracownik, właściciel |
| GET /raporty/zalegle-zwroty | zaległe zwroty | pracownik, właściciel |
| GET /raporty/rentownosc, /rentownosc-kategorii, /awaryjnosc, /klienci-ranking | raporty | właściciel |
| GET, POST, PATCH, DELETE /konta | konta personelu | administrator |
| GET /raporty/role-liczba-kont | liczba kont na rolę | administrator |

## Zasady działania

- Dane nie są usuwane fizycznie: dezaktywacja przez `is_active` lub status.
- Utworzenie wypożyczenia jest jedną transakcją: wszystkie pozycje albo żadna.
- Cena za dobę jest zapisywana w pozycji wypożyczenia z dnia wypożyczenia.
- Uszkodzenie wykryte przy zwrocie automatycznie tworzy zgłoszenie serwisowe.
- Sprzęt w serwisie lub uszkodzony nie może zostać wypożyczony.

## Kody błędów

400 błędne żądanie, 401 brak logowania, 403 brak uprawnień, 404 nie znaleziono,
409 konflikt (duplikat, niedostępny sprzęt, zły status), 422 błędne dane.