from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from app.db import get_db
from app.security import wymagaj_roli

PRACOWNIK = wymagaj_roli("pracownik", "wlasciciel")
WLASCICIEL = wymagaj_roli("wlasciciel")
ADMIN = wymagaj_roli("administrator")
KLIENT = wymagaj_roli("klient")

router = APIRouter(tags = ["Raporty i historia"])

def historia_klienta(db, id_klienta: int):
    wynik = db.execute(
        text(
            "SELECT id_wypozyczenia, status, data_wydania, planowana_data_zwrotu, data_zwrotu, "
            "COUNT(*) AS liczba_urzadzen, "
            "STRING_AGG(sprzet, ', ' ORDER BY sprzet) AS sprzet, "
            "SUM(cena_za_dobe) * GREATEST(1, COALESCE(data_zwrotu, planowana_data_zwrotu) - data_wydania) AS kwota "
            "FROM v_historia_wypozyczen "
            "WHERE id_klienta = :id AND status <> 'anulowane' "
            "GROUP BY id_wypozyczenia, status, data_wydania, planowana_data_zwrotu, data_zwrotu "
            "ORDER BY data_wydania DESC, id_wypozyczenia DESC"
        ),
        {"id": id_klienta},
    )
    return [dict(w) for w in wynik.mappings()]


@router.get("/moje-wypozyczenia")
def moje_wypozyczenia(uzytkownik = Depends(KLIENT), db = Depends(get_db)):
    klient = db.execute(
        text("SELECT id_klienta FROM klient WHERE id_uzytkownika = :id AND is_active"),
        {"id": uzytkownik["id_uzytkownika"]},
    ).first()
    if klient is None:
        raise HTTPException(status_code = 404, detail = "Twoje konto nie jest powiazane z zadnym klientem")
    return historia_klienta(db, klient[0])


@router.get("/klienci/{id_klienta}/historia", dependencies = [Depends(PRACOWNIK)])
def historia_wypozyczen_klienta(id_klienta: int, db = Depends(get_db)):
    istnieje = db.execute(
        text("SELECT 1 FROM klient WHERE id_klienta = :id AND is_active"),
        {"id": id_klienta},
    ).first()
    if istnieje is None:
        raise HTTPException(status_code = 404, detail = "Nie znaleziono klienta")
    return historia_klienta(db, id_klienta)


@router.get("/raporty/zalegle-zwroty", dependencies = [Depends(PRACOWNIK)])
def zalegle_zwroty(db = Depends(get_db)):
    wynik = db.execute(text("SELECT * FROM v_zalegle_zwroty ORDER BY dni_opoznienia DESC"))
    return [dict(w) for w in wynik.mappings()]


@router.get("/raporty/awaryjnosc", dependencies = [Depends(WLASCICIEL)])
def awaryjnosc(min_wypozyczen: int = Query(default = 1, ge = 1), db = Depends(get_db)):
    wynik = db.execute(
        text(
            "SELECT s.id_sprzetu, s.nazwa, w.liczba_wypozyczen, "
            "COALESCE(a.liczba_awarii, 0) AS liczba_awarii, "
            "ROUND(10.0 * COALESCE(a.liczba_awarii, 0) / w.liczba_wypozyczen, 2) AS awarie_na_10_wypozyczen "
            "FROM sprzet s "
            "JOIN (SELECT p.id_sprzetu, COUNT(*) AS liczba_wypozyczen "
            "      FROM pozycja_wypozyczenia p "
            "      JOIN wypozyczenie wy ON wy.id_wypozyczenia = p.id_wypozyczenia "
            "      WHERE wy.status IN ('aktywne', 'zakonczone') "
            "      GROUP BY p.id_sprzetu "
            "      HAVING COUNT(*) >= :min) w ON w.id_sprzetu = s.id_sprzetu "
            "LEFT JOIN (SELECT id_sprzetu, COUNT(*) AS liczba_awarii "
            "           FROM serwis WHERE is_active GROUP BY id_sprzetu) a ON a.id_sprzetu = s.id_sprzetu "
            "WHERE s.is_active "
            "ORDER BY awarie_na_10_wypozyczen DESC, s.nazwa"
        ),
        {"min": min_wypozyczen},
    )
    return [dict(w) for w in wynik.mappings()]


@router.get("/raporty/rentownosc", dependencies = [Depends(WLASCICIEL)])
def rentownosc(db = Depends(get_db)):
    wynik = db.execute(
        text(
            "SELECT id_sprzetu, nazwa, kategoria, cena_zakupu, przychod, koszt_napraw, "
            "wynik_netto, zwrot_inwestycji_procent "
            "FROM v_rentownosc_sprzetu ORDER BY wynik_netto DESC"
        )
    )
    return [dict(w) for w in wynik.mappings()]


@router.get("/raporty/rentownosc-kategorii", dependencies = [Depends(WLASCICIEL)])
def rentownosc_kategorii(db = Depends(get_db)):
    wynik = db.execute(
        text(
            "SELECT kategoria, COUNT(*) AS liczba_urzadzen, SUM(przychod) AS przychod, "
            "SUM(koszt_napraw) AS koszty_napraw, SUM(wynik_netto) AS wynik_netto, "
            "ROUND(AVG(zwrot_inwestycji_procent), 1) AS sredni_zwrot_proc "
            "FROM v_rentownosc_sprzetu "
            "GROUP BY kategoria "
            "HAVING SUM(przychod) > 0 "
            "ORDER BY sredni_zwrot_proc DESC"
        )
    )
    return [dict(w) for w in wynik.mappings()]


@router.get("/raporty/klienci-ranking", dependencies = [Depends(WLASCICIEL)])
def ranking_klientow(min_wypozyczen: int = Query(default = 1, ge = 1), db = Depends(get_db)):
    wynik = db.execute(
        text(
            "SELECT k.id_klienta, k.nazwa, "
            "COUNT(DISTINCT v.id_wypozyczenia) AS liczba_wypozyczen, "
            "SUM(v.przychod) AS laczna_wartosc, "
            "RANK() OVER (ORDER BY SUM(v.przychod) DESC) AS pozycja "
            "FROM klient k JOIN v_przychod_pozycji v ON v.id_klienta = k.id_klienta "
            "GROUP BY k.id_klienta, k.nazwa "
            "HAVING COUNT(DISTINCT v.id_wypozyczenia) >= :min "
            "ORDER BY pozycja"
        ),
        {"min": min_wypozyczen},
    )
    return [dict(w) for w in wynik.mappings()]


@router.get("/raporty/role-liczba-kont", dependencies = [Depends(ADMIN)])
def role_liczba_kont(db = Depends(get_db)):
    wynik = db.execute(
        text(
            "SELECT r.nazwa AS rola, COUNT(*) AS liczba_kont "
            "FROM uzytkownik u JOIN rola r ON r.id_roli = u.id_roli "
            "WHERE u.is_active GROUP BY r.nazwa ORDER BY r.nazwa"
        )
    )
    return [dict(w) for w in wynik.mappings()]