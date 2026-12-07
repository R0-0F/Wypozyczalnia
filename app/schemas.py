from typing import Optional, Literal, List
from pydantic import BaseModel, EmailStr, Field, model_validator, ConfigDict, field_validator
from decimal import Decimal
from datetime import date

StanSprzetu = Literal["nowy", "dobry", "zuzyty", "uszkodzony"]      #tablica stanów
RolaPersonelu = Literal["pracownik", "wlasciciel", "administrator"] #tablica ról
WZORZEC_LOGINU = r"^[A-Za-z0-9_.-]+$"

def konfig(przyklad: dict) -> ConfigDict:
    return ConfigDict(str_strip_whitespace=True, json_schema_extra={"examples": [przyklad]})

class KlientNowy(BaseModel):    #model jakie dane musi miec tworzenie nowego klienta
    model_config = konfig({
        "nazwa": "Firma Przykladowa",
        "nip": "1234567890",
        "email": "nowy.klient@example.com",
        "telefon": "600700800",
        "adres": "ul. Przykladowa 1, Wroclaw",
    })
    nazwa: str = Field(min_length = 1, max_length = 150)
    nip: Optional[str] = Field(default = None, pattern = r"^[0-9]{10}$")
    email: EmailStr
    telefon: Optional[str] = Field(default = None, max_length = 20)
    adres: Optional[str] = Field(default = None, max_length = 200)

class KlientEdycja(BaseModel):  #to samo ale przystko jest opcjonalne
    model_config = konfig({"telefon": "600700800"})
    nazwa: Optional[str] = Field(default = None, min_length = 1, max_length = 150)
    nip: Optional[str] = Field(default = None, pattern = r"^[0-9]{10}$")
    email: Optional[EmailStr] = None
    telefon: Optional[str] = Field(default = None, max_length = 20)
    adres: Optional[str] = Field(default = None, max_length = 200)

class KontoKlienta(BaseModel):  #tu tylko login dodajemy
    model_config = konfig({"login": "klient3"})
    login: str = Field(min_length = 3, max_length = 50)

class KategoriaNowa(BaseModel):
    model_config = konfig({"nazwa": "Efekty specjalne"})
    nazwa: str = Field(min_length = 1, max_length = 60)

class SprzetNowy(BaseModel):
    model_config = konfig({
        "id_kategorii": 2,
        "nazwa": "Reflektor LED PAR",
        "producent": "Chauvet",
        "model": "SlimPAR",
        "numer_seryjny": "SN-CHA-0003",
        "cena_zakupu": 900,
        "data_zakupu": "2026-11-01",
        "cena_za_dobe": 40,
        "stan_techniczny": "nowy",
    })
    id_kategorii: int = Field(gt = 0)
    nazwa: str = Field(min_length = 1, max_length = 120)
    producent: Optional[str] = Field(default = None, max_length = 80)
    model: Optional[str] = Field(default = None, max_length = 80)
    numer_seryjny: str = Field(min_length = 1, max_length = 60)
    cena_zakupu: Decimal = Field(gt = 0, max_digits = 10, decimal_places = 2)
    data_zakupu: date
    cena_za_dobe: Decimal = Field(gt = 0, max_digits = 8, decimal_places = 2)
    stan_techniczny: StanSprzetu = "dobry"

    @field_validator("data_zakupu")
    @classmethod
    def data_nie_z_przyszlosci(cls, wartosc):
        if wartosc > date.today():
            raise ValueError("Data zakupu nie moze byc z przyszlosci")
        return wartosc

class SprzetEdycja(BaseModel):
    model_config = konfig({"cena_za_dobe": 45})
    id_kategorii: Optional[int] = Field(default = None, gt = 0)
    nazwa: Optional[str] = Field(default = None, min_length = 1, max_length = 120)
    producent: Optional[str] = Field(default = None, max_length = 80)
    model: Optional[str] = Field(default = None, max_length = 80)
    numer_seryjny: Optional[str] = Field(default = None, min_length = 1, max_length = 60)
    cena_zakupu: Optional[Decimal] = Field(default = None, gt = 0, max_digits = 10, decimal_places = 2)
    data_zakupu: Optional[date] = None
    cena_za_dobe: Optional[Decimal] = Field(default = None, gt = 0, max_digits = 8, decimal_places = 2)
    stan_techniczny: Optional[StanSprzetu] = None

    @field_validator("data_zakupu")
    @classmethod
    def data_nie_z_przyszlosci(cls, wartosc):
        if wartosc is not None and wartosc > date.today():
            raise ValueError("Data zakupu nie moze byc z przyszlosci")
        return wartosc

class KontoPersonelu(BaseModel):
    model_config = konfig({"login": "pracownik3", "rola": "pracownik"})
    login: str = Field(min_length = 3, max_length = 50)
    rola: RolaPersonelu

class KontoEdycja(BaseModel):
    model_config = konfig({"rola": "pracownik"})
    rola: Optional[RolaPersonelu] = None
    is_active: Optional[bool] = None

class WypozyczenieNowe(BaseModel):
    model_config = konfig({
        "id_klienta": 4,
        "data_wydania": "2026-12-20",
        "planowana_data_zwrotu": "2026-12-22",
        "id_sprzetu": [1, 6],
        "uwagi": "Wesele, odbior osobisty",
    })
    id_klienta: int = Field(gt = 0)
    data_wydania: date
    planowana_data_zwrotu: date
    id_sprzetu: List[int] = Field(min_length = 1, max_length = 50)
    uwagi: Optional[str] = Field(default = None, max_length = 500)

    @model_validator(mode="after")
    def sprawdz_dane(self):
        if self.planowana_data_zwrotu < self.data_wydania:
            raise ValueError("Planowana data zwrotu nie moze byc wczesniejsza niz data wydania")
        if (self.planowana_data_zwrotu - self.data_wydania).days > 90:
            raise ValueError("Wypozyczenie nie moze trwac dluzej niz 90 dni")
        if len(set(self.id_sprzetu)) != len(self.id_sprzetu):
            raise ValueError("To samo urzadzenie wystepuje na liscie wiecej niz raz")
        return self

class StanPrzyZwrocie(BaseModel):
    id_sprzetu: int = Field(gt = 0)
    stan: StanSprzetu


class ZwrotWejscie(BaseModel):
    model_config = konfig({"stany": []})
    stany: List[StanPrzyZwrocie] = []


class AwariaNowa(BaseModel):
    model_config = konfig({"id_sprzetu": 7, "opis_usterki": "Brak dzwieku z lewego kanalu"})
    id_sprzetu: int = Field(gt = 0)
    opis_usterki: str = Field(min_length = 3, max_length = 1000)

class ZamkniecieSerwisu(BaseModel):
    model_config = konfig({
        "status": "naprawiony",
        "data_naprawy": "2026-12-10",
        "koszt_naprawy": 150,
    })
    status: Literal["naprawiony", "nienaprawialny"] = "naprawiony"
    data_naprawy: Optional[date] = None
    koszt_naprawy: Optional[Decimal] = Field(default=None, ge = 0, max_digits = 10, decimal_places = 2)

    @model_validator(mode = "after")
    def sprawdz_dane(self):
        if self.status == "naprawiony" and (self.data_naprawy is None or self.koszt_naprawy is None):
            raise ValueError("Naprawa wymaga daty naprawy i kosztu")
        return self

class ZmianaHasla(BaseModel):
    model_config = ConfigDict(json_schema_extra = {
        "examples": [{"stare_haslo": "obecne-haslo", "nowe_haslo": "nowe-haslo-123"}]
    })
    stare_haslo: str = Field(min_length = 1, max_length = 100)
    nowe_haslo: str = Field(min_length = 8, max_length = 100)

    @model_validator(mode = "after")
    def sprawdz_dane(self):
        if self.nowe_haslo == self.stare_haslo:
            raise ValueError("Nowe haslo musi byc inne niz obecne")
        return self