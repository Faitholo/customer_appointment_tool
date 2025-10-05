import os
import csv
import pytest
from io import StringIO
from unittest.mock import patch
import sys

import importlib.util

spec = importlib.util.spec_from_file_location("customers", os.path.join(os.path.dirname(__file__), "solution.py"))
customers = importlib.util.module_from_spec(spec)
sys.modules["customers"] = customers
spec.loader.exec_module(customers)

TEST_CSV = "test_appointments.csv"

@pytest.fixture(autouse=True)
def setup_and_teardown_csv():
    with open(TEST_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["email", "phone", "timestamp", "name", "date", "time"])
    yield
    if os.path.exists(TEST_CSV):
        os.remove(TEST_CSV)

@pytest.fixture(autouse=True)
def patch_csv_file(monkeypatch):
    monkeypatch.setattr(customers, "CSV_FILE", TEST_CSV)

def run_customers_with_args(args):
    with patch("sys.argv", args):
        with patch("sys.stdout", new_callable=StringIO) as fake_out:
            try:
                customers.main()
            except SystemExit:
                pass
            return fake_out.getvalue()

def read_csv_rows():
    with open(TEST_CSV, newline="") as f:
        return list(csv.DictReader(f))

def test_no_command():
    output = run_customers_with_args(["customers.py"])
    assert "ERROR: No command provided. Use <new>, <update>, or <read>." in output

def test_new_missing_args():
    output = run_customers_with_args(["customers.py", "new", "John"])
    assert "ERROR: Missing required arguments. Please provide all required fields." in output

def test_update_missing_args():
    output = run_customers_with_args(["customers.py", "update", "john.m@gmail.com"])
    assert "ERROR: Missing required arguments. Please provide all required fields." in output

def test_read_missing_args():
    output = run_customers_with_args(["customers.py", "read"])
    assert "ERROR: Missing required arguments. Please provide all required fields." in output

def test_new_duplicate_phone():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john1@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "new", "Jane Doe", "jane.doe@gmail.com", "+14155552671", "2025-09-25", "11:00"
    ])
    assert "ERROR: Phone number already exists." in output

def test_new_empty_required_fields():
    args = ["customers.py", "new", "", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"]
    output = run_customers_with_args(args)
    assert "ERROR: Missing required arguments. Please provide all required fields." in output

def test_new_invalid_date_format():
    output = run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "25-09-2025", "10:00"
    ])
    assert "ERROR: Date is not valid. Use the format YYYY-MM-DD." in output

def test_new_invalid_time_format():
    output = run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10am"
    ])
    assert "ERROR: Time is not valid. Use the format HH:MM (24 hour clock)." in output

def test_new_exact_time_conflict():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "new", "Jane Doe", "jane.doe@gmail.com", "+14155552672", "2025-09-25", "10:00"
    ])
    assert "ERROR: This time has already been booked." in output

@pytest.mark.parametrize("conflict_time", ["09:30", "10:30"])
def test_new_one_hour_buffer_conflict(conflict_time):
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "new", "Jane Doe", "jane.doe@gmail.com", "+14155552672", "2025-09-25", conflict_time
    ])
    assert "ERROR: There is an existing booking within an hour of your chosen time." in output

def test_new_time_slot_available_after_one_hour():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "new", "Jane Doe", "jane.doe@gmail.com", "+14155552672", "2025-09-25", "11:01"
    ])
    assert "New appointment created successfully for Jane Doe at 2025-09-25 11:01." in output

def test_new_too_many_args():
    output = run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00", "EXTRA"
    ])
    assert "ERROR: Inputs must follow the correct format: python customers.py new <name> <email> <phone> <date> <time>" in output

def test_new_weekend_booking():
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john2@gmail.com", "+14155552673", "2025-09-28", "10:00"
    ])
    after = read_csv_rows()
    assert "ERROR: Bookings are only allowed on weekdays (Monday to Friday)." in output
    assert before == after  

@pytest.mark.parametrize("time", ["07:59", "15:01", "20:00"])
def test_new_out_of_hours_booking(time):
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john3@gmail.com", "+14155552674", "2025-09-25", time
    ])
    after = read_csv_rows()
    assert "ERROR: Bookings are only allowed between 08:00 and 15:00." in output
    assert before == after  

@pytest.mark.parametrize("email", [
    "plainaddress", "missingatsign.com", "missingdomain@.com", "@missingusername.com"
])
def test_new_invalid_email_syntax(email):
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "new", "John Maxwell", email, "+14155552671", "2025-09-25", "10:00"
    ])
    after = read_csv_rows()
    assert "ERROR: Email not valid." in output
    assert before == after  

@pytest.mark.parametrize("phone", [
    "12345", "abcdefghij", "+1-800-INVALID", "++14155552671"
])
def test_new_invalid_phone_syntax(phone):
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", phone, "2025-09-25", "10:00"
    ])
    after = read_csv_rows()
    assert "ERROR: Phone number not valid." in output
    assert before == after  

def test_new_duplicate_email_error():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "new", "Jane Doe", "john.m@gmail.com", "+14155552672", "2025-09-25", "11:00"
    ])
    after = read_csv_rows()
    assert "ERROR: Email already exists." in output
    assert before == after  

def test_new_appointments_exactly_one_hour_apart():
    output1 = run_customers_with_args([
        "customers.py", "new", "Alice", "alice@gmail.com", "+14155550001", "2025-09-25", "10:00"
    ])
    assert "New appointment created successfully for Alice at 2025-09-25 10:00." in output1
    output2 = run_customers_with_args([
        "customers.py", "new", "Bob", "bob@gmail.com", "+14155550002", "2025-09-25", "11:00"
    ])
    assert "New appointment created successfully for Bob at 2025-09-25 11:00." in output2

def test_new_success_and_csv_content():
    output = run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    assert "New appointment created successfully for John Maxwell at 2025-09-25 10:00." in output
    rows = read_csv_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["name"] == "John Maxwell"
    assert row["email"] == "john.m@gmail.com"
    assert row["phone"] == "+14155552671"
    assert row["date"] == "2025-09-25"
    assert row["time"] == "10:00"
    assert row["timestamp"] == "2025-09-25 10:00"

def test_new_appointment_at_earliest_time():
    output = run_customers_with_args([
        "customers.py", "new", "Early Bird", "early@bird.com", "+14155550100", "2025-09-25", "08:00"
    ])
    assert "New appointment created successfully for Early Bird at 2025-09-25 08:00." in output

def test_new_appointment_at_latest_time():
    output = run_customers_with_args([
        "customers.py", "new", "Late Owl", "late@owl.com", "+14155550101", "2025-09-25", "15:00"
    ])
    assert "New appointment created successfully for Late Owl at 2025-09-25 15:00." in output
    
def test_update_with_too_many_args():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "phone", "+14155552671", "2025-09-25"
    ])
    assert "ERROR: Inputs must follow the correct format: python customers.py update <email> <date|time|email|phone> <value>" in output

def test_update_with_invalid_args():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "name", "John Neil"
    ])
    assert "ERROR: Inputs must use a valid argument: python customers.py update <email> <date|time|email|phone> <value>" in output
    
def test_update_time_success():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "time", "11:00"
    ])
    assert "Appointment for John Maxwell has been updated with the new time 11:00." in output

def test_update_email_success():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "email", "john.maxwell@gmail.com"
    ])
    assert "Appointment for John Maxwell has been updated with the new email john.maxwell@gmail.com." in output

def test_update_phone_success():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "phone", "+14155552699"
    ])
    assert "Appointment for John Maxwell has been updated with the new phone +14155552699." in output

def test_update_nonexistent_email():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "notfound@gmail.com", "date", "2025-09-26"
    ])
    assert "ERROR: Record not found for the provided email." in output

def test_update_invalid_date_weekend():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "date", "2025-09-28"
    ])
    assert "ERROR: Bookings are only allowed on weekdays (Monday to Friday)." in output

def test_update_time_conflict():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Jane Doe", "jane.doe@gmail.com", "+14155552672", "2025-09-25", "12:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "jane.doe@gmail.com", "time", "10:00"
    ])
    assert "ERROR: This time has already been booked." in output

def test_update_time_one_hour_buffer_conflict():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Jane Doe", "jane.doe@gmail.com", "+14155552672", "2025-09-25", "12:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "jane.doe@gmail.com", "time", "09:30"
    ])
    assert "ERROR: There is an existing booking within an hour of your chosen time." in output

def test_update_date_success_message():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "date", "2025-09-26"
    ])
    assert "Appointment for John Maxwell has been updated with the new date 2025-09-26." in output
    
@pytest.mark.parametrize("new_time", ["07:30", "16:00"])
def test_update_time_out_of_hours(new_time):
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "time", new_time
    ])
    assert "ERROR: Bookings are only allowed between 08:00 and 15:00." in output

def test_update_to_existing_phone():
    run_customers_with_args([
        "customers.py", "new", "Alice", "alice@gmail.com", "+14155550001", "2025-09-25", "09:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Bob", "bob@gmail.com", "+14155550002", "2025-09-25", "10:00"
    ])
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "update", "bob@gmail.com", "phone", "+14155550001"
    ])
    after = read_csv_rows()
    assert "ERROR: Phone number already exists." in output
    assert before == after

def test_update_to_existing_email():
    run_customers_with_args([
        "customers.py", "new", "Alice", "alice@gmail.com", "+14155550001", "2025-09-25", "09:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Bob", "bob@gmail.com", "+14155550002", "2025-09-25", "10:00"
    ])
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "update", "bob@gmail.com", "email", "alice@gmail.com"
    ])
    after = read_csv_rows()
    assert "ERROR: Email already exists." in output
    assert before == after

@pytest.mark.parametrize("invalid_email", [
    "plainaddress", "missingatsign.com", "missingdomain@.com", "@missingusername.com"
])
def test_update_invalid_email_format(invalid_email):
    run_customers_with_args([
        "customers.py", "new", "Alice", "alice@gmail.com", "+14155550001", "2025-09-25", "09:00"
    ])
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "update", "alice@gmail.com", "email", invalid_email
    ])
    after = read_csv_rows()
    assert "ERROR: Email not valid." in output
    assert before == after  

@pytest.mark.parametrize("invalid_phone", [
    "12345", "+1-800-INVALID", "++14155552671"
])
def test_update_invalid_phone_format(invalid_phone):
    run_customers_with_args([
        "customers.py", "new", "Alice", "alice@gmail.com", "+14155550001", "2025-09-25", "09:00"
    ])
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "update", "alice@gmail.com", "phone", invalid_phone
    ])
    after = read_csv_rows()
    assert "ERROR: Phone number not valid." in output
    assert before == after  

def test_update_invalid_date_format():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "date", "25-10-2025"
    ])
    assert "ERROR: Date is not valid. Use the format YYYY-MM-DD." in output

def test_update_invalid_time_format():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "time", "11am"
    ])
    assert "ERROR: Time is not valid. Use the format HH:MM (24 hour clock)." in output

def test_update_exact_time_conflict():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Alice", "alice@gmail.com", "+14155550001", "2025-09-25", "09:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "alice@gmail.com", "time", "10:00"
    ])
    assert "ERROR: This time has already been booked." in output

@pytest.mark.parametrize("conflict_time", ["09:30", "10:30"])
def test_update_one_hour_buffer_conflict(conflict_time):
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Jane Doe", "jane.doe@gmail.com", "+14155662671", "2025-09-25", "11:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "jane.doe@gmail.com", "time", conflict_time
    ])
    assert "ERROR: There is an existing booking within an hour of your chosen time." in output

def test_update_time_slot_available_after_one_hour():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Jane Doe", "jane.doe@gmail.com", "+14156552671", "2025-09-25", "11:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "jane.doe@gmail.com", "time", "11:01"
    ])
    assert "Appointment for Jane Doe has been updated with the new time 11:01." in output

def test_update_date_triggers_time_conflict():
    run_customers_with_args([
        "customers.py", "new", "Alice", "alice@gmail.com", "+14155550001", "2025-09-25", "10:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Bob", "bob@gmail.com", "+14155550002", "2025-09-26", "10:00"
    ])
    before = read_csv_rows()
    output = run_customers_with_args([
        "customers.py", "update", "bob@gmail.com", "date", "2025-09-25"
    ])
    after = read_csv_rows()
    assert "ERROR: This time has already been booked." in output
    assert before == after  

def test_update_time_success_and_csv_content():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "time", "11:00"
    ])
    assert "Appointment for John Maxwell has been updated with the new time 11:00." in output
    rows = read_csv_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["name"] == "John Maxwell"
    assert row["email"] == "john.m@gmail.com"
    assert row["phone"] == "+14155552671"
    assert row["date"] == "2025-09-25"
    assert row["time"] == "11:00"
    assert row["timestamp"] == "2025-09-25 11:00"

def test_update_date_success_and_csv_content():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "date", "2025-09-26"
    ])
    assert "Appointment for John Maxwell has been updated with the new date 2025-09-26." in output
    rows = read_csv_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["name"] == "John Maxwell"
    assert row["email"] == "john.m@gmail.com"
    assert row["phone"] == "+14155552671"
    assert row["date"] == "2025-09-26"
    assert row["time"] == "10:00"
    assert row["timestamp"] == "2025-09-26 10:00"

def test_update_email_success_and_csv_content():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "email", "john.maxwell@gmail.com"
    ])
    assert "Appointment for John Maxwell has been updated with the new email john.maxwell@gmail.com." in output
    rows = read_csv_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["name"] == "John Maxwell"
    assert row["email"] == "john.maxwell@gmail.com"
    assert row["phone"] == "+14155552671"
    assert row["date"] == "2025-09-25"
    assert row["time"] == "10:00"
    assert row["timestamp"] == "2025-09-25 10:00"

def test_update_phone_success_and_csv_content():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john.m@gmail.com", "phone", "+14155552699"
    ])
    assert "Appointment for John Maxwell has been updated with the new phone +14155552699." in output
    rows = read_csv_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["name"] == "John Maxwell"
    assert row["email"] == "john.m@gmail.com"
    assert row["phone"] == "+14155552699"
    assert row["date"] == "2025-09-25"
    assert row["time"] == "10:00"
    assert row["timestamp"] == "2025-09-25 10:00"

def test_update_empty_email():
    output = run_customers_with_args([
        "customers.py", "update", "", "date", "2025-09-26"
    ])
    assert "ERROR: Missing required arguments. Please provide all required fields." in output

def test_update_empty_field_value():
    run_customers_with_args([
        "customers.py", "new", "John Doe", "john@example.com", "+14155550001", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "john@example.com", "date", ""
    ])
    assert "ERROR: Missing required arguments. Please provide all required fields." in output

def test_update_time_to_earliest():
    run_customers_with_args([
        "customers.py", "new", "Update Early", "update.early@bird.com", "+14155550102", "2025-09-26", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "update.early@bird.com", "time", "08:00"
    ])
    assert "Appointment for Update Early has been updated with the new time 08:00." in output

def test_update_time_to_latest():
    run_customers_with_args([
        "customers.py", "new", "Update Late", "update.late@owl.com", "+14155550103", "2025-09-26", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "update", "update.late@owl.com", "time", "15:00"
    ])
    assert "Appointment for Update Late has been updated with the new time 15:00." in output

def test_read_empty_argument():
    output = run_customers_with_args([
        "customers.py", "read", ""
    ])
    assert "ERROR: Missing required arguments. Please provide all required fields." in output

def test_read_by_email_success():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "read", "john.m@gmail.com"
    ])
    assert "Appointment for john.m@gmail.com:" in output
    assert "John Maxwell, john.m@gmail.com, +14155552671, 2025-09-25, 10:00" in output

def test_read_by_email_not_found():
    output = run_customers_with_args([
        "customers.py", "read", "notfound@gmail.com"
    ])
    assert "ERROR: Record not found for the provided email." in output

def test_read_by_date_success():
    run_customers_with_args([
        "customers.py", "new", "John Maxwell", "john.m@gmail.com", "+14155552671", "2025-09-25", "10:00"
    ])
    output = run_customers_with_args([
        "customers.py", "read", "2025-09-25"
    ])
    assert "Appointments on 2025-09-25:" in output
    assert "John Maxwell, john.m@gmail.com, +14155552671, 2025-09-25, 10:00" in output

def test_read_by_date_not_found():
    output = run_customers_with_args([
        "customers.py", "read", "2025-09-30"
    ])
    assert "ERROR: Record not found for the provided date." in output

def test_read_with_too_many_args():
    output = run_customers_with_args([
        "customers.py", "read", "2025-09-30", "John Maxwell"
    ])
    assert "ERROR: Inputs must follow the correct format: python customers.py read <date|email>" in output

def test_read_by_date_multiple_appointments_numbered_list():
    run_customers_with_args([
        "customers.py", "new", "Alice", "alice@gmail.com", "+14155550001", "2025-09-25", "09:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Bob", "bob@gmail.com", "+14155550002", "2025-09-25", "10:00"
    ])
    run_customers_with_args([
        "customers.py", "new", "Carol", "carol@gmail.com", "+14155550003", "2025-09-25", "11:00"
    ])
    output = run_customers_with_args([
        "customers.py", "read", "2025-09-25"
    ])
    assert "Appointments on 2025-09-25:" in output
    assert "Alice, alice@gmail.com, +14155550001, 2025-09-25, 09:00" in output
    assert "Bob, bob@gmail.com, +14155550002, 2025-09-25, 10:00" in output
    assert "Carol, carol@gmail.com, +14155550003, 2025-09-25, 11:00" in output

def read_csv_rows():
    with open(TEST_CSV, newline="") as f:
        return list(csv.DictReader(f))