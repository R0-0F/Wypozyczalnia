from typing import Optional
from pydantic import BaseModel, EmailStr, Field #walidacje, formaty i ograniczenia formularzy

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