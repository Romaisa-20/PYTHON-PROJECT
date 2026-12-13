# Search query uses parameterized SQL so user input is not joined into SQL directly.
from datetime import date
from models.database import get_connection

def search_rooms(query):
    guests = int(query.get("guests", ["1"])[0])
    if guests < 1:
        raise ValueError("Guest count must be at least one.")
    city = query.get("city", [""])[0].strip()
    check_in = query.get("check_in", [""])[0]
    check_out = query.get("check_out", [""])[0]
    max_price = query.get("max_price", [""])[0]
    if check_in and check_out:
        #fromisoformat converts the string to date object and then compares the dates
        if date.fromisoformat(check_out) <= date.fromisoformat(check_in):
            raise ValueError("Check-out must be after check-in.")
    sql = ("SELECT r.id AS room_id,r.room_number,h.name AS hotel_name,h.city,"
           "rt.name AS room_type,rt.base_price,rt.max_guests FROM rooms r "
           "JOIN room_types rt ON r.room_type_id=rt.id JOIN hotels h ON rt.hotel_id=h.id "
           "WHERE r.status='active' AND rt.max_guests >= %s")
    params = [guests]
    if city:
        sql += " AND h.city LIKE %s"
        params.append("%" + city + "%")
    if max_price:
        sql += " AND rt.base_price <= %s"
        params.append(float(max_price))
    if check_in and check_out:
        sql += (" AND NOT EXISTS (SELECT 1 FROM bookings b WHERE b.room_id=r.id "
                "AND b.status='confirmed' AND b.check_in < %s AND b.check_out > %s)")
        params.extend([check_out, check_in])
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        #converts the list into tuple and executes the sql statemnet with paramters
        #fetchall() retrieves all matching room records.
        cursor.execute(sql, tuple(params))
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()
