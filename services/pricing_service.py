#dynamic pricing for hotel rooms
from datetime import date

#price caluclation for one night stay 
def calculate_nightly_price(base_price, stay_date, occupancy_percent, lead_days, rules):
    price = float(base_price)
    for rule in rules:
        if not rule.get("active", 1):
            continue
        change = float(rule["percent_change"])
        kind = rule["rule_type"]
        if kind == "season":
            if rule.get("start_date") and rule.get("end_date"):
                if rule["start_date"] <= stay_date <= rule["end_date"]:
                    price += price * change / 100
        elif kind == "occupancy":
            if occupancy_percent >= float(rule.get("min_occupancy") or 0):
                price += price * change / 100
        elif kind == "lead_time":
            if lead_days <= int(rule.get("max_lead_days") or 0):
                price += price * change / 100
    return round(max(price, 0), 2)


#admin can set new pricing rule for hotel based on season,occupany or timelead
def add_pricing_rule(form):
    name = form.get("name", "").strip()
    kind = form.get("rule_type", "")
    if not name or kind not in ("season", "occupancy", "lead_time"):
        raise ValueError("Enter a rule name and select a valid rule type.")
    percent = float(form.get("percent_change", "0"))
    from models.database import get_connection
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "INSERT INTO pricing_rules (name,rule_type,start_date,end_date,min_occupancy,"
            "max_lead_days,percent_change) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (name, kind, form.get("start_date") or None, form.get("end_date") or None,
             form.get("min_occupancy") or None, form.get("max_lead_days") or None, percent))
        connection.commit()
    finally:
        cursor.close()
        connection.close()

# Admin can delete a pricing rule
def get_pricing_rules():
    from models.database import get_connection

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM pricing_rules")
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def delete_pricing_rule(rule_id):
    from models.database import get_connection

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM pricing_rules WHERE id = %s",
            (rule_id,)
        )
        connection.commit()
    finally:
        cursor.close()
        connection.close()