import sys
import csv
import os
from datetime import datetime, timedelta
from email_validator import validate_email, EmailNotValidError
import phonenumbers

CSV_FILE = "appointments.csv"

FIELDS = ["email", "phone", "timestamp", "name", "date", "time"]

def load_appointments():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(FIELDS)
    with open(CSV_FILE, newline="") as f:
        return list(csv.DictReader(f))

def save_appointments(rows):
    with open(CSV_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

def is_valid_email(email):
    try:
        validate_email(email)
        return True
    except EmailNotValidError:
        return False

def is_valid_phone(phone):
    # Basic format checks
    if not isinstance(phone, str):
        return False
    stripped_number = phone.replace(" ", "")
    digits = ''.join(each for each in stripped_number if each.isdigit())
    if len(digits) < 10 or not (stripped_number.startswith("+") or stripped_number[0].isdigit()):
        return False
    if stripped_number.count("+") > 1 or (stripped_number.count("+") == 1 and not stripped_number.startswith("+")):
        return False
    if any(num.isalpha() for num in stripped_number):
        return False
    try:
        number = phonenumbers.parse(phone)
        return phonenumbers.is_valid_number(number)
    except Exception:
        return False

def is_valid_date(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.weekday() < 5
    except Exception:
        return False

def is_valid_time(time_str):
    try:
        t = datetime.strptime(time_str, "%H:%M").time()
        return (t >= datetime.strptime("08:00", "%H:%M").time() and
                t <= datetime.strptime("15:00", "%H:%M").time())
    except Exception:
        return False

def parse_time(time_str):
    return datetime.strptime(time_str, "%H:%M").time()

def parse_date(date_str):
    return datetime.strptime(date_str, "%Y-%m-%d").date()

def get_timestamp(date_str, time_str):
    return f"{date_str} {time_str}"

def time_conflict(rows, date, time, exclude_email=None):
    """Returns True if there is a conflict (same time or within 1 hour)"""
    new_dt = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
    for row in rows:
        if exclude_email and row["email"] == exclude_email:
            continue
        if row["date"] == date:
            existing_dt = datetime.strptime(f"{row['date']} {row['time']}", "%Y-%m-%d %H:%M")
            if abs((existing_dt - new_dt).total_seconds()) < 60*60:
                if existing_dt == new_dt:
                    return "taken"
                else:
                    return "buffer"
    return None

def print_error(msg):
    print(msg)
    sys.exit(1)

def main():
    if len(sys.argv) < 2:
        print_error("ERROR: No command provided. Use <new>, <update>, or <read>.")

    command = sys.argv[1].lower()
    rows = load_appointments()

    if command == "new":
        if len(sys.argv) < 7:
            print_error("ERROR: Missing required arguments. Please provide all required fields.")
        if len(sys.argv) > 7:
            print_error("ERROR: Inputs must follow the correct format: python customers.py new <name> <email> <phone> <date> <time>")
        name, email, phone, date, time = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]

        if not all([name, email, phone, date, time]):
            print_error("ERROR: Missing required arguments. Please provide all required fields.")

        if not is_valid_email(email):
            print_error("ERROR: Email not valid.")
        if any(r["email"].lower() == email.lower() for r in rows):
            print_error("ERROR: Email already exists.")

        if not is_valid_phone(phone):
            print_error("ERROR: Phone number not valid.")
        if any(r["phone"] == phone for r in rows):
            print_error("ERROR: Phone number already exists.")

        try:
            dt = datetime.strptime(date, "%Y-%m-%d")
        except Exception:
            print_error("ERROR: Date is not valid. Use the format YYYY-MM-DD.")
        if dt.weekday() >= 5:
            print_error("ERROR: Bookings are only allowed on weekdays (Monday to Friday).")

        try:
            t = datetime.strptime(time, "%H:%M").time()
        except Exception:
            print_error("ERROR: Time is not valid. Use the format HH:MM (24 hour clock).")
        if not (datetime.strptime("08:00", "%H:%M").time() <= t <= datetime.strptime("15:00", "%H:%M").time()):
            print_error("ERROR: Bookings are only allowed between 08:00 and 15:00.")

        conflict = time_conflict(rows, date, time)
        if conflict == "taken":
            print_error("ERROR: This time has already been booked.")
        elif conflict == "buffer":
            print_error("ERROR: There is an existing booking within an hour of your chosen time.")

        timestamp = get_timestamp(date, time)
        rows.append({
            "email": email,
            "phone": phone,
            "timestamp": timestamp,
            "name": name,
            "date": date,
            "time": time
        })
        save_appointments(rows)
        print(f"New appointment created successfully for {name} at {date} {time}.")

    elif command == "update":
        if len(sys.argv) < 5:
            print_error("ERROR: Missing required arguments. Please provide all required fields.")
        if len(sys.argv) > 5:
            print_error("ERROR: Inputs must follow the correct format: python customers.py update <email> <date|time|email|phone> <value>")
        email, argument, new_value = sys.argv[2], sys.argv[3], sys.argv[4]
        rows = load_appointments()
        idx = next((i for i, r in enumerate(rows) if r["email"].lower() == email.lower()), None)
        if idx is None:
            print_error("ERROR: Record not found for the provided email.")
        row = rows[idx]

        if argument.lower() == "date":    
            try:
                dt = datetime.strptime(new_value, "%Y-%m-%d")
                if dt.weekday() >= 5:
                    print_error("ERROR: Bookings are only allowed on weekdays (Monday to Friday).")
                conflict = time_conflict(rows, new_value, row["time"], exclude_email=email)
                if conflict == "taken":
                    print_error("ERROR: This time has already been booked.")
                elif conflict == "buffer":
                    print_error("ERROR: There is an existing booking within an hour of your chosen time.")
                rows[idx]["date"] = new_value
                rows[idx]["timestamp"] = get_timestamp(new_value, row["time"])
                save_appointments(rows)
                print(f"Appointment for {row['name']} has been updated with the new date {new_value}.")
                return
            except Exception:
                print_error("ERROR: Date is not valid. Use the format YYYY-MM-DD.")

        elif argument.lower() == "time":
            try:
                t = datetime.strptime(new_value, "%H:%M").time()
                if not (datetime.strptime("08:00", "%H:%M").time() <= t <= datetime.strptime("15:00", "%H:%M").time()):
                    print_error("ERROR: Bookings are only allowed between 08:00 and 15:00.")
                conflict = time_conflict(rows, row["date"], new_value, exclude_email=email)
                if conflict == "taken":
                    print_error("ERROR: This time has already been booked.")
                elif conflict == "buffer":
                    print_error("ERROR: There is an existing booking within an hour of your chosen time.")
                rows[idx]["time"] = new_value
                rows[idx]["timestamp"] = get_timestamp(row["date"], new_value)
                save_appointments(rows)
                print(f"Appointment for {row['name']} has been updated with the new time {new_value}.")
                return
            except Exception:
                print_error("ERROR: Time is not valid. Use the format HH:MM (24 hour clock).")

        elif argument.lower() == "email":
            if is_valid_email(new_value):
                if any(r["email"].lower() == new_value.lower() for r in rows if r["email"].lower() != email.lower()):
                    print_error("ERROR: Email already exists.")
                rows[idx]["email"] = new_value
                save_appointments(rows)
                print(f"Appointment for {row['name']} has been updated with the new email {new_value}.")
                return
            elif not is_valid_email(new_value):
                print_error("ERROR: Email not valid.")

        elif argument.lower() == "phone":
            if is_valid_phone(new_value):
                if any(r["phone"] == new_value for r in rows if r["email"].lower() != email.lower()):
                    print_error("ERROR: Phone number already exists.")
                rows[idx]["phone"] = new_value
                save_appointments(rows)
                print(f"Appointment for {row['name']} has been updated with the new phone {new_value}.")
                return
            elif not is_valid_phone(new_value):
                print_error("ERROR: Phone number not valid.")
    
        else:
            print_error("ERROR: Inputs must use a valid argument: python customers.py update <email> <date|time|email|phone> <value>")

    elif command == "read":
        if len(sys.argv) < 3:
            print_error("ERROR: Missing required arguments. Please provide all required fields.")
        if len(sys.argv) > 3:
            print_error("ERROR: Inputs must follow the correct format: python customers.py read <date|email>")
        arg = sys.argv[2]
        try:
            dt = datetime.strptime(arg, "%Y-%m-%d")
            found = [r for r in rows if r["date"] == arg]
            if not found:
                print_error("ERROR: Record not found for the provided date.")
            print(f"Appointments on {arg}:")
            for i, r in enumerate(found, 1):
                print(f"{i}. {r['name']}, {r['email']}, {r['phone']}, {r['date']}, {r['time']}")
        except Exception:
            found = next((r for r in rows if r["email"].lower() == arg.lower()), None)
            if not found:
                print_error("ERROR: Record not found for the provided email.")
            print(f"Appointment for {found['email']}:")
            print(f"{found['name']}, {found['email']}, {found['phone']}, {found['date']}, {found['time']}")
    else:
        print_error("ERROR: Invalid command. Supported commands are <new>, <update>, and <read>.")

if __name__ == "__main__":
    main()