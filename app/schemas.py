from typing import Optional, Literal, List
from pydantic import BaseModel, EmailStr, Field, model_validator
from decimal import Decimal
from datetime import date

StanSprzetu = Literal["nowy", "dobry", "zuzyty", "uszkodzony"]      #tablica stanów
RolaPersonelu = Literal["pracownik", "wlasciciel", "administrator"] #tablica ról

class KlientNowy(BaseModel):    #model jakie dane musi miec tworzenie nowego klienta
    nazwa: str = Field(min_length = 1, max_length = 150)
    nip: Optional[str] = Field(default = None, pattern = r"^[0-9]{10}$")
    email: EmailStr
    telefon: Optional[str] = Field(default = None, max_length = 20)
    adres: Optional[str] = Field(default = None, max_length = 200)

class KlientEdycja(BaseModel):  #to samo ale przystko jest opcjonalne
    nazwa: Optional[str] = Field(default = None, min_length = 1, max_length = 150)
    nip: Optional[str] = Field(default = None, pattern = r"^[0-9]{10}$")
    email: Optional[EmailStr] = None
    telefon: Optional[str] = Field(default = None, max_length = 20)
    adres: Optional[str] = Field(default = None, max_length = 200)

class KontoKlienta(BaseModel):  #tu tylko login dodajemy
    login: str = Field(min_length = 3, max_length = 50)

class KategoriaNowa(BaseModel):
    nazwa: str = Field(min_length = 1, max_length = 60)

class SprzetNowy(BaseModel):
    id_kategorii: int = Field(gt = 0)
    nazwa: str = Field(min_length = 1, max_length = 120)
    producent: Optional[str] = Field(default = None, max_length = 80)
    model: Optional[str] = Field(default = None, max_length = 80)
    numer_seryjny: str = Field(min_length = 1, max_length = 60)
    cena_zakupu: Decimal = Field(gt = 0, max_digits = 10, decimal_places = 2)
    data_zakupu: date
    cena_za_dobe: Decimal = Field(gt = 0, max_digits = 8, decimal_places = 2)
    stan_techniczny: StanSprzetu = "dobry"

class SprzetEdycja(BaseModel):
    id_kategorii: Optional[int] = Field(default = None, gt = 0)
    nazwa: Optional[str] = Field(default = None, min_length = 1, max_length = 120)
    producent: Optional[str] = Field(default = None, max_length = 80)
    model: Optional[str] = Field(default = None, max_length = 80)
    numer_seryjny: Optional[str] = Field(default = None, min_length = 1, max_length = 60)
    cena_zakupu: Optional[Decimal] = Field(default = None, gt = 0, max_digits = 10, decimal_places = 2)
    data_zakupu: Optional[date] = None
    cena_za_dobe: Optional[Decimal] = Field(default = None, gt = 0, max_digits = 8, decimal_places = 2)
    stan_techniczny: Optional[StanSprzetu] = None

class KontoPersonelu(BaseModel):
    login: str = Field(min_length = 3, max_length = 50)
    rola: RolaPersonelu

class KontoEdycja(BaseModel):
    rola: Optional[RolaPersonelu] = None
    is_active: Optional[bool] = None

class WypozyczenieNowe(BaseModel):
    id_klienta: int = Field(gt = 0)
    data_wydania: date
    planowana_data_zwrotu: date
    id_sprzetu: List[int] = Field(min_length = 1, max_length = 50)
    uwagi: Optional[str] = Field(default = None, max_length = 500)

    @model_validator(mode = "after")
    def sprawdz_dane(self):
        if self.planowana_data_zwrotu < self.data_wydania:
            raise ValueError("Planowana data zwrotu nie moze byc wczesniejsza niz data wydania")
        if len(set(self.id_sprzetu)) != len(self.id_sprzetu):
            raise ValueError("To samo urzadzenie wystepuje na liscie wiecej niz raz")
        return self

class StanPrzyZwrocie(BaseModel):
    id_sprzetu: int = Field(gt = 0)
    stan: StanSprzetu


class ZwrotWejscie(BaseModel):
    stany: List[StanPrzyZwrocie] = []


class AwariaNowa(BaseModel):
    id_sprzetu: int = Field(gt = 0)
    opis_usterki: str = Field(min_length = 3, max_length = 1000)

class ZamkniecieSerwisu(BaseModel):
    status: Literal["naprawiony", "nienaprawialny"] = "naprawiony"
    data_naprawy: Optional[date] = None
    koszt_naprawy: Optional[Decimal] = Field(default=None, ge = 0, max_digits = 10, decimal_places = 2)

    @model_validator(mode = "after")
    def sprawdz_dane(self):
        if self.status == "naprawiony" and (self.data_naprawy is None or self.koszt_naprawy is None):
            raise ValueError("Naprawa wymaga daty naprawy i kosztu")
        return self