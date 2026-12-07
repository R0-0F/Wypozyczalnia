-- Role: amin, wlasciciel, pracownik, klient
INSERT INTO rola (nazwa, opis) VALUES
    ('administrator', 'Zarzadza kontami personelu i rolami'),
    ('wlasciciel', 'Uprawnienia pracownika plus raporty'),
    ('pracownik', 'Obsluga klientow, wypozyczen i serwisu'),
    ('klient', 'Przeglada wlasna historie wypozyczen');

-- Uzytkownicy: admin, wlasciciel, pracownik, pracownik, klient, klient
INSERT INTO uzytkownik (id_roli, login, haslo_hash) VALUES
    (1, 'admin', 'DO_ZMIANY'),
    (2, 'wlasciciel', 'DO_ZMIANY'),
    (3, 'pracownik1', 'DO_ZMIANY'),
    (3, 'pracownik2', 'DO_ZMIANY'),
    (4, 'klient1', 'DO_ZMIANY'),
    (4, 'klient2', 'DO_ZMIANY');

-- Klienci: 1 i 2 mają przypisane konta
INSERT INTO klient (id_uzytkownika, nazwa, nip, email, telefon, adres) VALUES
  (5, 'Jan Kowalski', NULL, 'jan.kowalski@email.com', '000100200', 'ul. Kwiatowa 5, Wroclaw'),
  (6, 'Fundacja JWP', '1231231230', 'biuro@fundacjajwp.com', '000111222', 'ul. Rynek 10, Wroclaw'),
  (NULL, 'Studio Eventowe DC', '1234567890', 'kontakt@DCevents.com', '001002003', 'ul. Legnicka 48, Wroclaw'),
  (NULL, 'Anna Wisniewska', NULL, 'anna.w@email.com', '102103104', NULL),
  (NULL, 'Marek Zielinski DJ', NULL, 'zielu123@email.com', '111222333', NULL),
  (NULL, 'Klub Studencki Bajer', NULL, 'bajer@prw.edu.pl', '222444666', 'Wittiga 6, Wroclaw'),
  (NULL, 'Pub Gwint', '5557778889', 'pubgwint@email.com', '333444555', 'ul. Oławska 12, Wroclaw'),
  (NULL, 'Agencja Koncertowa Śruba', '9876543210', 'srubaak@email.com', '999998997', 'ul. Swidnicka 3, Wroclaw');

-- Kategorie sprzętu: naglosnienie, oswietlenie, scena, multimedia
INSERT INTO kategoria_sprzetu (nazwa) VALUES
    ('Naglosnienie'), ('Oswietlenie'), ('Scena i konstrukcje'), ('Multimedia');

-- Sprzęt: przykłady
INSERT INTO sprzet (id_kategorii, nazwa, producent, model, numer_seryjny, cena_zakupu, data_zakupu, cena_za_dobe, stan_techniczny) VALUES
    (1, 'Kolumna aktywna JBL ON123', 'JBL', 'ON123', 'SN-JBL-0001', 3200, '2025-03-10', 90, 'dobry'),
    (1, 'Kolumna aktywna JBL ON123', 'JBL', 'ON123', 'SN-JBL-0002', 3200, '2025-03-10', 90, 'dobry'),
    (1, 'Subwoofer DRAUSS HF19', 'DRAUSS', 'HF19', 'SN-DRA-0001', 6500, '2024-11-05', 150, 'dobry'),
    (1, 'Mikser cyfrowy X32', 'Behringer', 'X32', 'SN-BEH-0001', 9800, '2024-06-20', 200, 'dobry'),
    (1, 'Mikser analogowy MG12XU', 'Yamaha', 'MG12XU', 'SN-YAM-0001', 1800, '2023-09-15', 70, 'dobry'),
    (2, 'Reflektor LED PAR', 'Chauvet', 'SlimPAR', 'SN-CHA-0001', 900, '2025-01-12', 40, 'dobry'),
    (2, 'Reflektor LED PAR', 'Chauvet', 'SlimPAR', 'SN-CHA-0002', 900, '2025-01-12', 40, 'dobry'),
    (2, 'Glowica ruchoma Beam 230', 'Colorstage', 'Beam230', 'SN-COL-0001', 4200, '2024-08-30', 120, 'uszkodzony'),
    (2, 'Wytwornica dymu', 'Antari', 'Z-1500', 'SN-ANT-0001', 1100, '2025-02-01', 60, 'dobry'),
    (3, 'Podest sceniczny 2x1m', NULL, NULL, 'SN-POD-0001', 1500, '2023-05-22', 80, 'zuzyty'),
    (3, 'Krata aluminiowa 3m', NULL, NULL, 'SN-KRA-0001', 700, '2024-03-14', 35, 'dobry'),
    (4, 'Projektor laserowy', 'Epson', 'EB-L200', 'SN-EPS-0001', 5200, '2025-06-18', 180, 'dobry'),
    (1, 'Mikrofon dynamiczny SM58', 'Shure', 'SM58', 'SN-SHU-0001', 400, '2025-09-01', 25, 'nowy');

-- Wypożyczenia: 1-5 zakonczone, 6 zaległe, 7 w terminie, 8 rezerwacja
INSERT INTO wypozyczenie (id_klienta, id_pracownika, data_wydania, planowana_data_zwrotu, data_zwrotu, status) VALUES
    (1, 3, CURRENT_DATE - 90, CURRENT_DATE - 87, CURRENT_DATE - 87, 'zakonczone'),
    (2, 3, CURRENT_DATE - 75, CURRENT_DATE - 73, CURRENT_DATE - -72, 'zakonczone'),
    (3, 4, CURRENT_DATE - 60, CURRENT_DATE - 58, CURRENT_DATE - 58, 'zakonczone'),
    (1, 4, CURRENT_DATE - 45, CURRENT_DATE - 42, CURRENT_DATE - 42, 'zakonczone'),
    (4, 3, CURRENT_DATE - 35, CURRENT_DATE - 32, CURRENT_DATE - 32, 'zakonczone'),
    (2, 4, CURRENT_DATE - 14, CURRENT_DATE - 9, NULL, 'aktywne'),
    (5, 3, CURRENT_DATE - 1, CURRENT_DATE + 10, NULL, 'aktywne'),
    (3, 4, CURRENT_DATE + 5, CURRENT_DATE + 8, NULL, 'rezerwacja');

-- Pozycje wypożyczeń, gdzie cena jest ceną z dnia wypożyczenia
INSERT INTO pozycja_wypozyczenia (id_wypozyczenia, id_sprzetu, cena_za_dobe, stan_przy_wydaniu, stan_przy_zwrocie) VALUES
    (1, 1, 80, 'dobry', 'dobry'),
    (1, 5, 70, 'dobry', 'dobry'),
    (2, 2, 90, 'dobry', 'dobry'),
    (2, 7, 40, 'dobry', 'dobry'),
    (3, 1, 85, 'dobry', 'dobry'),
    (3, 3, 150, 'dobry', 'dobry'),
    (3, 9, 60, 'dobry', 'dobry'),
    (4, 1, 90, 'dobry', 'dobry'),
    (4, 6, 40, 'dobry', 'dobry'),
    (5, 2, 90, 'dobry', 'dobry'),
    (5, 8, 120, 'dobry', 'dobry'),
    (5, 10, 80, 'zuzyty', 'uszkodzony'),
    (6, 4, 200, 'dobry', NULL),
    (6, 11, 35, 'dobry', NULL),
    (7, 3, 150, 'dobry', NULL),
    (7, 12, 180, 'nowy', NULL),
    (8, 1, 90, 'dobry', NULL),
    (8, 5, 70, 'dobry', NULL);

-- Serwis: sprzet 2 ma 3 awarie, sprzet 10 jedną, a sprzet 8 jest w naprawie
INSERT INTO serwis (id_sprzetu, id_zglaszajacego, data_zgloszenia, opis_usterki, data_naprawy, koszt_naprawy, status) VALUES
    (2, 3, CURRENT_DATE - 60, 'Brak dzwieku z lewego kanalu', CURRENT_DATE - 56, 250, 'naprawiony'),
    (2, 3, CURRENT_DATE - 40, 'Uszkodzona obudowa glosnika', CURRENT_DATE - 36, 180, 'naprawiony'),
    (2, 4, CURRENT_DATE - 20, 'Szum przy wysokiej glosnosci', CURRENT_DATE - 17, 120, 'naprawiony'),
    (10, 3, CURRENT_DATE - 30, 'Peknieta plyta podestu', CURRENT_DATE - 25, 90, 'naprawiony'),
    (8, 4, CURRENT_DATE - 9, 'Zablokowany silnik glowicy', NULL, NULL, 'w_naprawie');