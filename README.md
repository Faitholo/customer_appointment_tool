# Customer Appointment Tool

A command-line tool for managing customer appointments with validation, conflict detection, and CSV storage.

## Description

The Customer Appointment Tool is a Python-based command-line application that allows you to create, update, and read customer appointments. It features robust validation for email addresses and phone numbers, prevents scheduling conflicts with a one-hour buffer between appointments, and stores all data in a CSV file format.

## Features

- **Create new appointments** with full validation
- **Update existing appointments** (date, time, email, or phone)
- **Read appointments** by date or email
- **Email validation** using industry-standard validation
- **Phone number validation** with international format support
- **Scheduling conflict prevention** with one-hour buffer between appointments
- **Business hours enforcement** (8:00 AM - 3:00 PM, weekdays only)
- **CSV data storage** for easy data management and portability

## Requirements

- Python 3.7+
- See `requirements.txt` for Python dependencies:
  - python-dateutil==2.9.0.post0
  - pytest==8.4.1
  - pytest-asyncio==0.25.1
  - email-validator==2.3.0
  - phonenumbers==9.0.13
  - validators==0.35.0

## Installation

1. Clone or download this repository
2. Navigate to the project directory
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Creating a New Appointment

```bash
python solution.py new <name> <email> <phone> <date> <time>
```

**Example:**
```bash
python solution.py new "John Maxwell" "john.maxwell@gmail.com" "+14155552671" "2025-09-25" "10:00"
```

**Validation Rules:**
- **Email**: Must be a valid email format
- **Phone**: Must be a valid international phone number format
- **Date**: Must be in YYYY-MM-DD format and on a weekday (Monday-Friday)
- **Time**: Must be in HH:MM format (24-hour) between 08:00 and 15:00
- **Conflicts**: No appointments within 1 hour of each other
- **Uniqueness**: Email and phone must be unique across all appointments

### Updating an Appointment

```bash
python solution.py update <email> <field> <new_value>
```

**Available fields:** `date`, `time`, `email`, `phone`

**Examples:**
```bash
python solution.py update "john.maxwell@gmail.com" "time" "11:00"
python solution.py update "john.maxwell@gmail.com" "date" "2025-09-26"
python solution.py update "john.maxwell@gmail.com" "email" "john.new@gmail.com"
python solution.py update "john.maxwell@gmail.com" "phone" "+14155552699"
```

### Reading Appointments

**By email:**
```bash
python solution.py read <email>
```

**By date:**
```bash
python solution.py read <YYYY-MM-DD>
```

**Examples:**
```bash
python solution.py read "john.maxwell@gmail.com"
python solution.py read "2025-09-25"
```

## Data Storage

Appointments are stored in `appointments.csv` with the following fields:
- `email`: Customer email address
- `phone`: Customer phone number
- `timestamp`: Combined date and time (YYYY-MM-DD HH:MM)
- `name`: Customer name
- `date`: Appointment date (YYYY-MM-DD)
- `time`: Appointment time (HH:MM)

## Business Rules

### Scheduling Constraints
- **Business Hours**: 8:00 AM to 3:00 PM (08:00 - 15:00)
- **Business Days**: Monday through Friday only
- **Time Buffer**: Minimum 1-hour gap between appointments
- **No Overlaps**: Exact time slots cannot be double-booked

### Validation Requirements
- **Email Format**: Must pass RFC-compliant email validation
- **Phone Format**: Must be valid international phone number
- **Date Format**: YYYY-MM-DD required
- **Time Format**: HH:MM in 24-hour format required
- **Uniqueness**: Each email and phone can only have one appointment

## Error Handling

The application provides clear error messages for common issues:

- Invalid command usage
- Missing required arguments
- Invalid email or phone format
- Scheduling conflicts
- Weekend or after-hours booking attempts
- Duplicate email or phone numbers
- Record not found errors

## Testing

Run the test suite using pytest:

```bash
pytest test.py
```

The test suite includes comprehensive tests for:
- Command validation
- Input validation
- Scheduling conflict detection
- Data persistence
- Error handling
- Edge cases

## Examples

### Complete Workflow Example

```bash
# Create a new appointment
python solution.py new "Alice Johnson" "alice@example.com" "+14155551234" "2025-09-25" "09:00"

# Create another appointment (with proper time buffer)
python solution.py new "Bob Smith" "bob@example.com" "+14155555678" "2025-09-25" "10:30"

# Update Alice's time
python solution.py update "alice@example.com" "time" "14:00"

# Read all appointments for the date
python solution.py read "2025-09-25"

# Read specific appointment by email
python solution.py read "alice@example.com"
```

## Project Structure

```
customer_appointment_tool/
├── solution.py          # Main application code
├── test.py             # Comprehensive test suite
├── requirements.txt    # Python dependencies
├── README.md          # This documentation
├── appointments.csv   # Data storage (created automatically)
└── my_project_venv/   # Virtual environment
```

## Contributing

1. Ensure all tests pass before submitting changes
2. Follow the existing code style and validation patterns
3. Add tests for any new functionality
4. Update documentation as needed

## License

This project is provided as-is for educational and practical use.