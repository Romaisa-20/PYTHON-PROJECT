# Booking logic: validate dates, lock the room row, check conflicts, price,
# insert the booking and payment, then commit all changes together.
from datetime import date
from models.database import get_connection
from services.pricing_service import calculate_nightly_price

def create_booking(user_id, room_id, check_in_text, check_out_text, guests):
    try:
        check_in = date.fromisoformat(check_in_text)
        check_out = date.fromisoformat(check_out_text)
    except ValueError:
        raise ValueError("Enter valid check-in and check-out dates.")
    if check_out <= check_in:
        raise ValueError("Check-out must be after check-in.")
    if guests < 1:
        raise ValueError("At least one guest is required.")

    #cursor allows Python to execute SQL queries
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        #staer_transaction begins new transaction allowing multiple sql quries to be execsuted as a single unit 
        connection.start_transaction()
        # Lock this room row so two requests for the same room cannot pass
        # the availability check at the same time (use InnoDB tables).
        cursor.execute(
            "SELECT r.id,rt.base_price,rt.max_guests FROM rooms r "
            "JOIN room_types rt ON r.room_type_id=rt.id "
            "WHERE r.id=%s AND r.status='active' FOR UPDATE", (room_id,))
        room = cursor.fetchone()
        if not room:
            raise ValueError("Room was not found or is under maintenance.")
        if guests > room["max_guests"]:
            raise ValueError("Guest count is greater than room capacity.")
        cursor.execute(
            "SELECT id FROM bookings WHERE room_id=%s AND status='confirmed' "
            "AND check_in < %s AND check_out > %s",
            (room_id, check_out, check_in))
        if cursor.fetchone():
            raise ValueError("This room is already booked for some of these dates.")

        cursor.execute("SELECT COUNT(*) AS total FROM rooms WHERE status='active'")
        total_rooms = max(cursor.fetchone()["total"], 1)
        cursor.execute(
            "SELECT COUNT(DISTINCT room_id) AS total FROM bookings "
            "WHERE status='confirmed' AND check_in <= %s AND check_out > %s",
            (check_in, check_in))
        occupancy = cursor.fetchone()["total"] * 100 / total_rooms
        cursor.execute("SELECT * FROM pricing_rules WHERE active=1")
        rules = cursor.fetchall()

        lead_days = max((check_in - date.today()).days, 0)
        total_price = 0
        #toordinal() converts a date into a numerical day value, and fromordinal() converts it back into a date.
        for offset in range((check_out - check_in).days):
            night = date.fromordinal(check_in.toordinal() + offset)
            total_price += calculate_nightly_price(
                room["base_price"], night, occupancy, lead_days, rules)

        cursor.execute(
            "INSERT INTO bookings (user_id,room_id,check_in,check_out,guests,total_price) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            (user_id, room_id, check_in, check_out, guests, round(total_price, 2)))
        booking_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO payments (booking_id,amount,payment_status) VALUES (%s,%s,'paid')",
            (booking_id, round(total_price, 2)))
        connection.commit()
        return booking_id, round(total_price, 2)
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

def cancel_booking(user_id, booking_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.start_transaction()
        cursor.execute("SELECT * FROM bookings WHERE id=%s AND user_id=%s FOR UPDATE",
                       (booking_id, user_id))
        booking = cursor.fetchone()
        if not booking:
            raise ValueError("Booking not found.")
        if booking["status"] != "confirmed":
            raise ValueError("Only confirmed bookings can be cancelled.")
        # Simple classroom refund policy: full refund at least 2 days before check-in.
        refund = float(booking["total_price"]) if (booking["check_in"] - date.today()).days >= 2 else 0
        cursor.execute("UPDATE bookings SET status='cancelled' WHERE id=%s", (booking_id,))
        if refund:
            cursor.execute("UPDATE payments SET payment_status='refunded' WHERE booking_id=%s",
                           (booking_id,))
        connection.commit()
        return refund
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def modify_booking(user_id, booking_id, new_check_in, new_check_out, new_guests):
    try:
        check_in = date.fromisoformat(new_check_in)
        check_out = date.fromisoformat(new_check_out)
    except ValueError:
        raise ValueError("Enter valid booking dates.")

    if check_out <= check_in:
        raise ValueError("Check-out must be after check-in.")

    if new_guests < 1:
        raise ValueError("At least one guest is required.")

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute(
            "SELECT * FROM bookings WHERE id=%s AND user_id=%s FOR UPDATE",
            (booking_id, user_id)
        )
        booking = cursor.fetchone()

        if not booking:
            raise ValueError("Booking not found.")

        if booking["status"] != "confirmed":
            raise ValueError("Only confirmed bookings can be modified.")

        room_id = booking["room_id"]

        cursor.execute(
            "SELECT r.id, rt.base_price, rt.max_guests "
            "FROM rooms r JOIN room_types rt ON r.room_type_id=rt.id "
            "WHERE r.id=%s AND r.status='active' FOR UPDATE",
            (room_id,)
        )
        room = cursor.fetchone()

        if not room:
            raise ValueError("Room is not available.")

        if new_guests > room["max_guests"]:
            raise ValueError("Guest count exceeds room capacity.")

        cursor.execute(
            "SELECT id FROM bookings "
            "WHERE room_id=%s AND status='confirmed' "
            "AND id<>%s AND check_in < %s AND check_out > %s",
            (room_id, booking_id, check_out, check_in)
        )

        if cursor.fetchone():
            raise ValueError("Room is already booked for these dates.")

        cursor.execute(
            "SELECT COUNT(*) AS total FROM rooms WHERE status='active'"
        )
        total_rooms = max(cursor.fetchone()["total"], 1)

        cursor.execute(
            "SELECT COUNT(DISTINCT room_id) AS total FROM bookings "
            "WHERE status='confirmed' AND check_in <= %s AND check_out > %s",
            (check_in, check_in)
        )
        occupancy = cursor.fetchone()["total"] * 100 / total_rooms

        cursor.execute("SELECT * FROM pricing_rules WHERE active=1")
        rules = cursor.fetchall()

        lead_days = max((check_in - date.today()).days, 0)
        total_price = 0

        for offset in range((check_out - check_in).days):
            night = date.fromordinal(check_in.toordinal() + offset)

            total_price += calculate_nightly_price(
                room["base_price"], night, occupancy, lead_days, rules
            )

        total_price = round(total_price, 2)

        cursor.execute(
            "UPDATE bookings SET check_in=%s, check_out=%s, "
            "guests=%s, total_price=%s WHERE id=%s",
            (check_in, check_out, new_guests, total_price, booking_id)
        )

        cursor.execute(
            "UPDATE payments SET amount=%s WHERE booking_id=%s",
            (total_price, booking_id)
        )

        connection.commit()
        return total_price

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()
