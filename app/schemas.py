from typing import Optional, Literal
from pydantic import BaseModel, EmailStr, Field #walidacje, formaty i ograniczenia formularzy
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