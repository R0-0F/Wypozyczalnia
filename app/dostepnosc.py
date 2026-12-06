from sqlalchemy import text

def czy_dostepny(db, id_sprzetu: int, data_od, data_do) -> bool:
    kolizja = db.execute(
        text(
            "SELECT 1 FROM pozycja_wypozyczenia p "
            "JOIN wypozyczenie w ON w.id_wypozyczenia = p.id_wypozyczenia "
            "WHERE p.id_sprzetu = :id AND w.status IN ('rezerwacja', 'aktywne') "
            "AND w.data_wydania <= :data_do "
            "AND (w.status = 'aktywne' OR w.planowana_data_zwrotu >= :data_od) "
            "UNION ALL "
            "SELECT 1 FROM serwis "
            "WHERE id_sprzetu = :id AND status IN ('zgloszony', 'w_naprawie') "
            "LIMIT 1"
        ),
        {"id": id_sprzetu, "data_od": data_od, "data_do": data_do},
    ).first()
    return kolizja is None