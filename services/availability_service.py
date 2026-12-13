# Date-range logic used to decide whether a room is free.
def dates_are_valid(check_in, check_out):
    return check_out > check_in

def ranges_overlap(start_a, end_a, start_b, end_b):
    # If these are both true, the stays overlap.
    return start_a < end_b and end_a > start_b

def room_is_available(room_id, check_in, check_out, existing_bookings):
    for booking in existing_bookings:
        if booking["room_id"] == room_id and booking["status"] == "confirmed":
            if ranges_overlap(check_in, check_out, booking["check_in"], booking["check_out"]):
                return False
    return True


#this works like if the coming part has dates but alreday there is booking so it overlaps 
# and vice vera like the person has checkout dates later from that day and someone wants to book the room for that 
#day so it overlaps
