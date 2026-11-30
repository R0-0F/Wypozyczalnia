import os                                           #czyta zmienne systemowe
from dotenv import load_dotenv                      #wczytuje .env
from sqlalchemy import create_engine                #tworzy silnik

load_dotenv()                                       #wczytujemy .env dla DATABASE_URL
engine = create_engine(os.getenv("DATABASE_URL"))   #na podstawie adresu bazy z .env tworzy engine

def get_db():                                       #funckja do dawania endpointom polaczenie
    with engine.begin() as conn:                    #otwiera polaczenie na silniku i zaczyna transakcje
        yield conn                                  #taki return ale czekający