-- widok pierwszy, przychód z każdej pozycji dla zakonczonych wypozyczen
CREATE VIEW v_przychod_pozycji AS
SELECT p.id_pozycji, p.id_sprzetu, w.id_wypozyczenia, w.id_klienta, 
    GREATEST(1, w.data_zwrotu - w.data_wydania) AS liczba_dni, 
    p.cena_za_dobe * GREATEST(1, w.data_zwrotu - w.data_wydania) AS przychod
FROM pozycja_wypozyczenia p
JOIN wypozyczenie w ON w.id_wypozyczenia = p.id_wypozyczenia
WHERE w.status = 'zakonczone';

-- widok drugi, rentownosc urzadzen dla wlasciciela firmy
CREATE VIEW v_rentownosc_sprzetu AS
SELECT s.id_sprzetu, s.nazwa, k.nazwa AS kategoria, s.cena_zakupu,
    COALESCE(pr.przychod, 0) AS przychod, 
    COALESCE(sv.koszt, 0) AS koszt_napraw,
    COALESCE(pr.przychod, 0) - COALESCE(sv.koszt, 0) - s.cena_zakupu AS wynik_netto,
    ROUND(100.0 * (COALESCE(pr.przychod, 0) - COALESCE(sv.koszt, 0)) / s.cena_zakupu, 1) AS zwrot_inwestycji_procent
FROM sprzet s
JOIN kategoria_sprzetu k ON k.id_kategorii = s.id_kategorii
LEFT JOIN (SELECT id_sprzetu, SUM(przychod) AS przychod FROM v_przychod_pozycji GROUP BY id_sprzetu) pr ON pr.id_sprzetu = s.id_sprzetu
LEFT JOIN (SELECT id_sprzetu, SUM(koszt_naprawy) AS koszt FROM serwis WHERE status = 'naprawiony' GROUP BY id_sprzetu) sv ON sv.id_sprzetu = s.id_sprzetu
WHERE s.is_active;

-- widok trzeci, historia wypozyczen dla klienta i pracownika
CREATE VIEW v_historia_wypozyczen AS
SELECT w.id_wypozyczenia, w.id_klienta, w.status, w.data_wydania, w.planowana_data_zwrotu, w.data_zwrotu, s.nazwa AS sprzet, p.cena_za_dobe, p.stan_przy_wydaniu, p.stan_przy_zwrocie
FROM wypozyczenie w
JOIN pozycja_wypozyczenia p ON p.id_wypozyczenia = w.id_wypozyczenia
JOIN sprzet s ON s.id_sprzetu = p.id_sprzetu;

-- widok czwarty, zaległe zwroty dla pracownika
CREATE VIEW v_zalegle_zwroty AS
SELECT w.id_wypozyczenia, k.nazwa AS klient, k.telefon, w.planowana_data_zwrotu, 
CURRENT_DATE - w.planowana_data_zwrotu AS dni_opoznienia,
COUNT(p.id_pozycji) AS liczba_pozycji
FROM wypozyczenie w
JOIN klient k ON k.id_klienta = w.id_klienta
JOIN pozycja_wypozyczenia p ON p.id_wypozyczenia = w.id_wypozyczenia
WHERE w.status = 'aktywne' AND w.planowana_data_zwrotu < CURRENT_DATE
GROUP BY w.id_wypozyczenia, k.nazwa, k.telefon, w.planowana_data_zwrotu;