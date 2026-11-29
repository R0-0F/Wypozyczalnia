CREATE DOMAIN stan_sprzetu AS VARCHAR(20) CHECK (VALUE IN('nowy', 'dobry', 'zuzyty', 'uszkodzony'));
-- własna domena, typ danych, tekst jako jedna z 4 wartosci
CREATE TABLE rola(
    id_roli     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nazwa       VARCHAR(30) NOT NULL UNIQUE,
    opis        VARCHAR(200),
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE uzytkownik (
    id_uzytkownika  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_roli         INTEGER NOT NULL REFERENCES rola(id_roli),
    login           VARCHAR(50) NOT NULL UNIQUE,
    haslo_hash      VARCHAR(255) NOT NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE klient (
    id_klienta      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_uzytkownika  INTEGER UNIQUE REFERENCES uzytkownik(id_uzytkownika),
    nazwa           VARCHAR(150) NOT NULL,
    nip             CHAR(10) UNIQUE CHECK (nip ~ '^[0-9]{10}$'),
    email           VARCHAR(120) NOT NULL UNIQUE CHECK (email LIKE '%@%'),
    telefon         VARCHAR(20),
    adres           VARCHAR(200),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE kategoria_sprzetu (
    id_kategorii    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nazwa           VARCHAR(60) NOT NULL UNIQUE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE sprzet (
    id_sprzetu      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_kategorii    INTEGER NOT NULL REFERENCES kategoria_sprzetu(id_kategorii),
    nazwa           VARCHAR(120) NOT NULL,
    producent       VARCHAR(80),
    model           VARCHAR(80),
    numer_seryjny   VARCHAR(60) NOT NULL UNIQUE,
    cena_zakupu     NUMERIC(10, 2) NOT NULL CHECK (cena_zakupu > 0),
    data_zakupu     DATE NOT NULL,
    cena_za_dobe    NUMERIC(8, 2) NOT NULL CHECK (cena_za_dobe > 0),
    stan_techniczny stan_sprzetu NOT NULL DEFAULT 'dobry',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE wypozyczenie (
    id_wypozyczenia         INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_klienta              INTEGER NOT NULL REFERENCES klient(id_klienta),
    id_pracownika           INTEGER NOT NULL REFERENCES uzytkownik(id_uzytkownika),
    data_wydania            DATE NOT NULL DEFAULT CURRENT_DATE,
    planowana_data_zwrotu   DATE NOT NULL,
    data_zwrotu             DATE,
    status                  VARCHAR(15) NOT NULL DEFAULT 'aktywne' CHECK (status IN('rezerwacja', 'aktywne', 'zakonczone', 'anulowane')),
    uwagi                   TEXT,
    is_active               BOOLEAN NOT NULL DEFAULT TRUE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (planowana_data_zwrotu >= data_wydania),
    CHECK (data_zwrotu IS NULL OR data_zwrotu >= data_wydania)
);

CREATE TABLE pozycja_wypozyczenia (
    id_pozycji          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_wypozyczenia     INTEGER NOT NULL REFERENCES wypozyczenie(id_wypozyczenia),
    id_sprzetu          INTEGER NOT NULL REFERENCES sprzet(id_sprzetu),
    cena_za_dobe        NUMERIC(8, 2) NOT NULL CHECK (cena_za_dobe > 0),
    stan_przy_wydaniu stan_sprzetu  NOT NULL,
    stan_przy_zwrocie stan_sprzetu,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id_wypozyczenia, id_sprzetu)
);

CREATE TABLE serwis (
    id_serwisu          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_sprzetu          INTEGER NOT NULL REFERENCES sprzet(id_sprzetu),
    id_zglaszajacego    INTEGER NOT NULL REFERENCES uzytkownik(id_uzytkownika),
    data_zgloszenia     DATE NOT NULL DEFAULT CURRENT_DATE,
    opis_usterki        TEXT NOT NULL,
    data_naprawy        DATE,
    koszt_naprawy       NUMERIC(10,2) CHECK (koszt_naprawy IS NULL OR koszt_naprawy >= 0),
    status              VARCHAR(15) NOT NULL DEFAULT 'zgloszony' CHECK (status IN ('zgloszony','w_naprawie','naprawiony','nienaprawialny')),
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (data_naprawy IS NULL OR data_naprawy >= data_zgloszenia),
    CHECK (status <> 'naprawiony' OR (data_naprawy IS NOT NULL AND koszt_naprawy IS NOT NULL))
);

-- własne indeksy do szybkich filtrowań i łączeń
CREATE INDEX idx_sprzet_kategoria ON sprzet(id_kategorii);
CREATE INDEX idx_wyp_klient       ON wypozyczenie(id_klienta);
CREATE INDEX idx_wyp_status_daty  ON wypozyczenie(status, data_wydania);
CREATE INDEX idx_poz_sprzet       ON pozycja_wypozyczenia(id_sprzetu);
CREATE INDEX idx_serwis_sprzet    ON serwis(id_sprzetu, status);

-- 'Updater', funkcja która przy każdej zmianie będzie zmieniać updated_at
CREATE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['rola', 'uzytkownik','klient','kategoria_sprzetu', 'sprzet','wypozyczenie','pozycja_wypozyczenia','serwis'] LOOP
        EXECUTE format('CREATE TRIGGER trg_%s_updated BEFORE UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION set_updated_at()', t, t);
    END LOOP;
END $$;