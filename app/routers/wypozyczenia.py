from datetime import date
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from app.db import get_db
from app.dostepnosc import czy_dostepny
from app.schemas import WypozyczenieNowe, ZwrotWejscie
from app.security import wymagaj_roli

PRACOWNIK = wymagaj_roli("pracownik", "wlasciciel")

router = APIRouter(prefix = "/wypozyczenia", tags = ["Wypożyczenia"])

def pobierz_wypozyczenie(db, id_wypozyczenia: int):
    naglowek = db.execute(
        text(
            "SELECT w.id_wypozyczenia, w.id_klienta, k.nazwa AS klient, w.id_pracownika, "
            "u.login AS pracownik, w.data_wydania, w.planowana_data_zwrotu, w.data_zwrotu, "
            "w.status, w.uwagi "
            "FROM wypozyczenie w "
            "JOIN klient k ON k.id_klienta = w.id_klienta "
            "JOIN uzytkownik u ON u.id_uzytkownika = w.id_pracownika "
            "WHERE w.id_wypozyczenia = :id AND w.is_active"
        ),
        {"id": id_wypozyczenia},
    ).mappings().first()
    if naglowek is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono wypozyczenia")

    pozycje = [
        dict(p)
        for p in db.execute(
            text(
                "SELECT p.id_sprzetu, s.nazwa, p.cena_za_dobe, "
                "p.stan_przy_wydaniu, p.stan_przy_zwrocie "
                "FROM pozycja_wypozyczenia p JOIN sprzet s ON s.id_sprzetu = p.id_sprzetu "
                "WHERE p.id_wypozyczenia = :id ORDER BY s.nazwa"
            ),
            {"id": id_wypozyczenia},
        ).mappings()
    ]

    wynik = dict(naglowek)
    koniec = wynik["data_zwrotu"] or wynik["planowana_data_zwrotu"]
    dni = max(1, (koniec - wynik["data_wydania"]).days)
    wynik["liczba_dni"] = dni
    wynik["kwota"] = sum(p["cena_za_dobe"] for p in pozycje) * dni
    wynik["pozycje"] = pozycje
    return wynik


def zablokuj_wypozyczenie(db, id_wypozyczenia: int):
    wiersz = db.execute(
        text(
            "SELECT id_wypozyczenia, status, data_wydania FROM wypozyczenie "
            "WHERE id_wypozyczenia = :id AND is_active FOR UPDATE"
        ),
        {"id": id_wypozyczenia},
    ).mappings().first()
    if wiersz is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono wypozyczenia")
    return dict(wiersz)

@router.get("", dependencies = [Depends(PRACOWNIK)])
def lista_wypozyczen(
    status: Optional[Literal["rezerwacja", "aktywne", "zakonczone", "anulowane"]] = None,
    id_klienta: Optional[int] = None,
    db=Depends(get_db),
):
    warunki = ["w.is_active"]
    parametry = {}
    if status:
        warunki.append("w.status = :status")
        parametry["status"] = status
    if id_klienta is not None:
        warunki.append("w.id_klienta = :id_klienta")
        parametry["id_klienta"] = id_klienta

    zapytanie = (
        "SELECT w.id_wypozyczenia, k.nazwa AS klient, w.data_wydania, "
        "w.planowana_data_zwrotu, w.data_zwrotu, w.status "
        "FROM wypozyczenie w JOIN klient k ON k.id_klienta = w.id_klienta "
        "WHERE " + " AND ".join(warunki) +
        " ORDER BY w.data_wydania DESC, w.id_wypozyczenia DESC"
    )
    return [dict(w) for w in db.execute(text(zapytanie), parametry).mappings()]

@router.get("/{id_wypozyczenia}", dependencies=[Depends(PRACOWNIK)])
def szczegoly_wypozyczenia(id_wypozyczenia: int, db = Depends(get_db)):
    return pobierz_wypozyczenie(db, id_wypozyczenia)


@router.post("", status_code = 201)
def utworz_wypozyczenie(
    dane: WypozyczenieNowe,
    uzytkownik=Depends(PRACOWNIK),
    db=Depends(get_db),
):
    dzis = date.today()
    if dane.data_wydania < dzis:
        raise HTTPException(status_code = 422, detail = "Data wydania nie moze byc w przeszlosci")

    klient = db.execute(
        text("SELECT 1 FROM klient WHERE id_klienta = :id AND is_active"),
        {"id": dane.id_klienta},
    ).first()
    if klient is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono klienta")

    sprzety = db.execute(
        text(
            "SELECT id_sprzetu, nazwa, cena_za_dobe, stan_techniczny FROM sprzet "
            "WHERE id_sprzetu = ANY(CAST(:ids AS INTEGER[])) AND is_active "
            "ORDER BY id_sprzetu FOR UPDATE"
        ),
        {"ids": dane.id_sprzetu},
    ).mappings().all()

    brakujace = set(dane.id_sprzetu) - {s["id_sprzetu"] for s in sprzety}
    if brakujace:
        raise HTTPException(
            status_code = 404,
            detail = f"Nie znaleziono sprzetu o numerach: {sorted(brakujace)}",
        )

    niedostepne = [
        f"{s['nazwa']} (nr {s['id_sprzetu']})"
        for s in sprzety
        if s["stan_techniczny"] == "uszkodzony"
        or not czy_dostepny(db, s["id_sprzetu"], dane.data_wydania, dane.planowana_data_zwrotu)
    ]
    if niedostepne:
        raise HTTPException(
            status_code = 409,
            detail = "Niedostepny sprzet w tym terminie: " + ", ".join(niedostepne),
        )

    status = "rezerwacja" if dane.data_wydania > dzis else "aktywne"
    id_wypozyczenia = db.execute(
        text(
            "INSERT INTO wypozyczenie "
            "(id_klienta, id_pracownika, data_wydania, planowana_data_zwrotu, status, uwagi) "
            "VALUES (:id_klienta, :id_pracownika, :data_wydania, :planowana_data_zwrotu, "
            ":status, :uwagi) RETURNING id_wypozyczenia"
        ),
        {
            "id_klienta": dane.id_klienta,
            "id_pracownika": uzytkownik["id_uzytkownika"],
            "data_wydania": dane.data_wydania,
            "planowana_data_zwrotu": dane.planowana_data_zwrotu,
            "status": status,
            "uwagi": dane.uwagi,
        },
    ).scalar()

    for s in sprzety:
        db.execute(
            text(
                "INSERT INTO pozycja_wypozyczenia "
                "(id_wypozyczenia, id_sprzetu, cena_za_dobe, stan_przy_wydaniu) "
                "VALUES (:wyp, :sprzet, :cena, :stan)"
            ),
            {
                "wyp": id_wypozyczenia,
                "sprzet": s["id_sprzetu"],
                "cena": s["cena_za_dobe"],
                "stan": s["stan_techniczny"],
            },
        )

    return pobierz_wypozyczenie(db, id_wypozyczenia)

@router.post("/{id_wypozyczenia}/wydaj", dependencies = [Depends(PRACOWNIK)])
def wydaj_rezerwacje(id_wypozyczenia: int, db = Depends(get_db)):
    wyp = zablokuj_wypozyczenie(db, id_wypozyczenia)
    if wyp["status"] != "rezerwacja":
        raise HTTPException(status_code = 409, detail = "Wydac mozna tylko rezerwacje")
    if wyp["data_wydania"] > date.today():
        raise HTTPException(status_code = 409, detail = "Termin wydania jeszcze nie nastapil")

    uszkodzone = db.execute(
        text(
            "SELECT s.nazwa FROM pozycja_wypozyczenia p "
            "JOIN sprzet s ON s.id_sprzetu = p.id_sprzetu "
            "WHERE p.id_wypozyczenia = :id AND s.stan_techniczny = 'uszkodzony'"
        ),
        {"id": id_wypozyczenia},
    ).all()
    if uszkodzone:
        nazwy = ", ".join(w[0] for w in uszkodzone)
        raise HTTPException(status_code = 409, detail = f"Uszkodzony sprzet w rezerwacji: {nazwy}")

    db.execute(
        text(
            "UPDATE pozycja_wypozyczenia p SET stan_przy_wydaniu = s.stan_techniczny "
            "FROM sprzet s WHERE s.id_sprzetu = p.id_sprzetu AND p.id_wypozyczenia = :id"
        ),
        {"id": id_wypozyczenia},
    )
    db.execute(
        text("UPDATE wypozyczenie SET status = 'aktywne' WHERE id_wypozyczenia = :id"),
        {"id": id_wypozyczenia},
    )
    return pobierz_wypozyczenie(db, id_wypozyczenia)


@router.post("/{id_wypozyczenia}/zwrot")
def zwroc_wypozyczenie(
    id_wypozyczenia: int,
    dane: Optional[ZwrotWejscie] = None,
    uzytkownik = Depends(PRACOWNIK),
    db=Depends(get_db),
):
    wyp = zablokuj_wypozyczenie(db, id_wypozyczenia)
    if wyp["status"] != "aktywne":
        raise HTTPException(
            status_code = 409,
            detail = f"Zwrot mozliwy tylko dla aktywnego wypozyczenia (obecny status: {wyp['status']})",
        )

    stany = dane.stany if dane else []
    nalezace = {
        w[0]
        for w in db.execute(
            text("SELECT id_sprzetu FROM pozycja_wypozyczenia WHERE id_wypozyczenia = :id"),
            {"id": id_wypozyczenia},
        )
    }
    for s in stany:
        if s.id_sprzetu not in nalezace:
            raise HTTPException(
                status_code = 422,
                detail = f"Urzadzenie nr {s.id_sprzetu} nie nalezy do tego wypozyczenia",
            )

    db.execute(
        text(
            "UPDATE pozycja_wypozyczenia SET stan_przy_zwrocie = stan_przy_wydaniu "
            "WHERE id_wypozyczenia = :id"
        ),
        {"id": id_wypozyczenia},
    )
    for s in stany:
        db.execute(
            text(
                "UPDATE pozycja_wypozyczenia SET stan_przy_zwrocie = :stan "
                "WHERE id_wypozyczenia = :id AND id_sprzetu = :sprzet"
            ),
            {"stan": s.stan, "id": id_wypozyczenia, "sprzet": s.id_sprzetu},
        )

    db.execute(
        text(
            "UPDATE wypozyczenie SET status = 'zakonczone', data_zwrotu = CURRENT_DATE "
            "WHERE id_wypozyczenia = :id"
        ),
        {"id": id_wypozyczenia},
    )
    db.execute(
        text(
            "UPDATE sprzet s SET stan_techniczny = p.stan_przy_zwrocie "
            "FROM pozycja_wypozyczenia p "
            "WHERE p.id_sprzetu = s.id_sprzetu AND p.id_wypozyczenia = :id"
        ),
        {"id": id_wypozyczenia},
    )
    db.execute(
        text(
            "INSERT INTO serwis (id_sprzetu, id_zglaszajacego, opis_usterki) "
            "SELECT id_sprzetu, :uzytkownik, "
            "'Uszkodzenie stwierdzone przy zwrocie wypozyczenia ' || CAST(:id AS TEXT) "
            "FROM pozycja_wypozyczenia "
            "WHERE id_wypozyczenia = :id AND stan_przy_zwrocie = 'uszkodzony'"
        ),
        {"uzytkownik": uzytkownik["id_uzytkownika"], "id": id_wypozyczenia},
    )

    wynik = pobierz_wypozyczenie(db, id_wypozyczenia)
    wynik["opoznienie_dni"] = max(0, (wynik["data_zwrotu"] - wynik["planowana_data_zwrotu"]).days)
    return wynik

@router.post("/{id_wypozyczenia}/anuluj", dependencies = [Depends(PRACOWNIK)])
def anuluj_rezerwacje(id_wypozyczenia: int, db = Depends(get_db)):
    wyp = zablokuj_wypozyczenie(db, id_wypozyczenia)
    if wyp["status"] != "rezerwacja":
        raise HTTPException(status_code = 409, detail = "Anulowac mozna tylko rezerwacje")

    db.execute(
        text("UPDATE wypozyczenie SET status = 'anulowane' WHERE id_wypozyczenia = :id"),
        {"id": id_wypozyczenia},
    )
    return pobierz_wypozyczenie(db, id_wypozyczenia)