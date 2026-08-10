"""
COVISAFE - Vaccination Centre Management System
Corrected version.

Summary of bugs fixed from the original:
1. `if enter == 'P' or 'p':` type checks were always True (a non-empty string
   is truthy on its own). Replaced with `enter in ('P', 'p')` style checks.
2. `u = 'yes'` was only assigned inside the successful-login branch, but the
   `while u == "yes":` loop was outside that branch due to broken
   indentation -> NameError on a wrong login. Fixed by nesting the loop
   correctly inside the successful-login branch.
3. Slot decrement + `INSERT INTO record` were nested only inside the final
   `else:` of the age check, so registrations for the 12-18 and 18-45 age
   brackets never decremented the slot count and never got logged in the
   `record` table. Fixed so it runs after any branch of the age check.
4. Second-dose registration hardcoded `FD = "NO"` even though the person
   already received dose 1. Fixed to `FD = "YES"`.
5. The entire "user" flow (`enter == 'U'`) was accidentally nested inside
   the programmer's dose-6 update block because of indentation drift, so a
   normal user could never reach it. Restructured as a top-level branch.
6. SQL statements were built with .format() directly (SQL injection risk)
   and int columns (c_code, pincode) were wrapped in quotes. Replaced with
   parameterized queries (%s placeholders).
7. `name = input(...)` was missing before use in one "add new record"
   branch (COVISHIELD dose 1), causing NameError.
8. A stray `print("Enter 2 to add a new record")` was missing its `print()`
   call in one branch (it was written as a bare string literal, a no-op).
9. Missing/duplicate `if`s that should have been `elif`s, which could let
   more than one branch execute for the same age bracket.
10. Six nearly-identical blocks of code (one per vaccine/dose table) were
    consolidated into shared functions to remove duplication - this is what
    let bugs like #3 and #7 hide in only *some* of the copies.
11. New connections were opened repeatedly without closing old ones.
    Replaced with a single shared connection/cursor.
12. Missing input validation (e.g. non-numeric input for ages/codes would
    crash the whole program) - added basic validation.
"""

import mysql.connector as connector


DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "covid",
}

# Maps a programmer menu choice (1-6) to its table name and a friendly label
CENTRE_TABLES = {
    1: "COVISHIELD_1",
    2: "COVISHIELD_2",
    3: "COVAXIN_1",
    4: "COVAXIN_2",
    5: "COVISHIELD_BOOSTER",
    6: "COVAXIN_BOOSTER",
}

# Maps a user's dose stage (1=first dose, 2=second dose, 3=booster) and
# vaccine name to the table that holds available slots for that dose.
DOSE_TABLES = {
    (1, "covishield"): "COVISHIELD_1",
    (1, "covaxin"): "COVAXIN_1",
    (2, "covishield"): "COVISHIELD_2",
    (2, "covaxin"): "COVAXIN_2",
    (3, "covishield"): "COVISHIELD_BOOSTER",
    (3, "covaxin"): "COVAXIN_BOOSTER",
}

PROGRAMMER_ID = "prog@123"


# --------------------------------------------------------------------------
# Setup
# --------------------------------------------------------------------------

def connect_db():
    return connector.connect(**DB_CONFIG)


def create_tables(cursor):
    centre_table_ddl = """
        CREATE TABLE IF NOT EXISTS {name} (
            C_CODE INT PRIMARY KEY,
            C_NAME VARCHAR(30),
            PINCODE INT,
            AREA VARCHAR(30),
            NOD12TO18 INT,
            NOD18TO45 INT,
            NOD45ABOVE INT
        )
    """
    for table_name in CENTRE_TABLES.values():
        cursor.execute(centre_table_ddl.format(name=table_name))

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS RECORD (
            AADHAR_NO BIGINT PRIMARY KEY,
            NAME VARCHAR(30),
            AGE INT,
            GENDER VARCHAR(1),
            MOBILE_NO VARCHAR(10),
            VACCINE_NAME CHAR(20),
            FD CHAR(3),
            SD CHAR(3),
            BD CHAR(3)
        )
    """)


# --------------------------------------------------------------------------
# Small input helpers (so a bad input doesn't crash the whole program)
# --------------------------------------------------------------------------

def read_int(prompt):
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Please enter a whole number.")


def age_column(age):
    """Return the NOD.. column name that matches an age, or None if the
    age is too young for any bracket."""
    if 12 <= age < 18:
        return "NOD12TO18"
    if 18 <= age < 45:
        return "NOD18TO45"
    if age >= 45:
        return "NOD45ABOVE"
    return None


# --------------------------------------------------------------------------
# Programmer actions
# --------------------------------------------------------------------------

def update_centre_record(conn, cursor, table):
    code = read_int("Enter the vaccination centre code to be updated: ")
    age = read_int("Enter 12 for 12-18, 18 for 18-45, 45 for 45 and above: ")
    column = age_column(age)
    if column is None:
        print("Invalid age bracket.")
        return
    slots = read_int("Enter the number of slots left: ")
    cursor.execute(
        f"UPDATE {table} SET {column} = %s WHERE C_CODE = %s",
        (slots, code),
    )
    conn.commit()
    print("UPDATION SUCCESSFUL")


def add_centre_record(conn, cursor, table):
    code = read_int("Enter the vaccination centre code: ")
    name = input("Enter the vaccination centre name: ")
    pin = read_int("Enter the pin code of the area: ")
    area = input("Enter the area of the centre: ")
    slots_12to18 = read_int("Enter the slots left for 12 to 18: ")
    slots_18to45 = read_int("Enter the slots left for 18 to 45: ")
    slots_45above = read_int("Enter the slots left for 45 and above: ")
    cursor.execute(
        f"INSERT INTO {table} VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (code, name, pin, area, slots_12to18, slots_18to45, slots_45above),
    )
    conn.commit()
    print("ADDITION SUCCESSFUL")


def delete_centre_record(conn, cursor, table):
    code = read_int("Enter the vaccination centre code: ")
    cursor.execute(f"DELETE FROM {table} WHERE C_CODE = %s", (code,))
    conn.commit()
    print("DELETION SUCCESSFUL")


def manage_table(conn, cursor, table):
    print("Enter 1 to update existing record")
    print("Enter 2 to add a new record")
    print("Enter 3 to delete a record")
    entry = read_int("Enter choice: ")
    if entry == 1:
        update_centre_record(conn, cursor, table)
    elif entry == 2:
        add_centre_record(conn, cursor, table)
    elif entry == 3:
        delete_centre_record(conn, cursor, table)
    else:
        print("Invalid choice.")


def programmer_menu(conn, cursor):
    login_id = input("Enter the programmer id: ")
    if login_id != PROGRAMMER_ID:
        print("OOPS! programmer_id is incorrect")
        return

    continue_as_programmer = True
    while continue_as_programmer:
        print()
        print("ENTER 1 FOR UPDATING RECORDS FOR COVISHIELD DOSE#1")
        print("ENTER 2 FOR UPDATING RECORDS FOR COVISHIELD DOSE#2")
        print("ENTER 3 FOR UPDATING RECORDS FOR COVAXIN DOSE#1")
        print("ENTER 4 FOR UPDATING RECORDS FOR COVAXIN DOSE#2")
        print("ENTER 5 FOR UPDATING RECORDS FOR COVISHIELD BOOSTER DOSE")
        print("ENTER 6 FOR UPDATING RECORDS FOR COVAXIN BOOSTER DOSE")
        choice = read_int("Enter your choice: ")

        table = CENTRE_TABLES.get(choice)
        if table is None:
            print("Invalid choice.")
        else:
            manage_table(conn, cursor, table)

        again = input("Do you wish to continue as programmer? (yes/no): ")
        continue_as_programmer = again.strip().lower() == "yes"


# --------------------------------------------------------------------------
# User (public) actions
# --------------------------------------------------------------------------

def register_dose(conn, cursor, dose_stage):
    """dose_stage: 1 = first dose, 2 = second dose, 3 = booster dose."""
    vaccine = input("Enter the name of the vaccine (covaxin/covishield): ").strip().lower()
    table = DOSE_TABLES.get((dose_stage, vaccine))
    if table is None:
        print("Invalid vaccine name.")
        return

    pin = read_int("Enter the pincode of the area where you want the centre to be: ")
    cursor.execute(f"SELECT * FROM {table} WHERE PINCODE = %s", (pin,))
    centres = cursor.fetchall()

    if not centres:
        print("No centres found for that pincode.")
        return

    for centre in centres:
        print(centre)

    code = read_int("Enter the vaccination centre code you prefer: ")
    name = input("Enter your name: ")
    age = read_int("Enter your age: ")
    aadhar = read_int("Enter your aadhar number: ")
    mobile = input("Enter mobile number: ")
    gender = input("Enter F for female and M for male: ").strip().upper()[:1]

    column = age_column(age)
    if column is None:
        print("Sorry, this vaccine is not available for your age.")
        return

    vaccine_name = "COVISHIELD" if vaccine == "covishield" else "COVAXIN"

    # FD/SD/BD reflect the doses completed *after* this registration.
    if dose_stage == 1:
        fd, sd, bd = "YES", "NO", "NO"
    elif dose_stage == 2:
        fd, sd, bd = "YES", "YES", "NO"
    else:
        fd, sd, bd = "YES", "YES", "YES"

    # Decrement the slot and log the registration - this now runs for every
    # age bracket, not just the 45+ bracket like in the original.
    cursor.execute(
        f"UPDATE {table} SET {column} = {column} - 1 WHERE C_CODE = %s",
        (code,),
    )
    conn.commit()

    cursor.execute(
        "INSERT INTO RECORD VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (aadhar, name, age, gender, mobile, vaccine_name, fd, sd, bd),
    )
    conn.commit()
    print("SUCCESSFULLY REGISTERED")


def user_menu(conn, cursor):
    print("ENTER 1 IF YOU HAVE NOT TAKEN THE FIRST DOSE")
    print("ENTER 2 IF YOU HAVE TAKEN THE FIRST DOSE")
    print("ENTER 3 IF YOU HAVE TAKEN THE SECOND DOSE")
    entry = read_int("Enter your choice: ")
    if entry in (1, 2, 3):
        register_dose(conn, cursor, entry)
    else:
        print("Invalid choice.")


# --------------------------------------------------------------------------
# Main program
# --------------------------------------------------------------------------

def main():
    conn = connect_db()
    cursor = conn.cursor()
    create_tables(cursor)
    conn.commit()

    print("-" * 40)
    print("WELCOME TO COVISAFE")
    print("-" * 40)

    while True:
        print()
        print("Help us know whether you are programmer or user")
        print()
        print("IF YOU ARE PROGRAMMER ENTER P")
        print("IF YOU ARE USER ENTER U")
        print("IF YOU WANT TO LEAVE ENTER L")
        print()
        enter = input("Enter: ").strip().lower()
        print("-" * 40)

        if enter == "p":
            programmer_menu(conn, cursor)
        elif enter == "u":
            user_menu(conn, cursor)
        elif enter == "l":
            break
        else:
            print("Invalid option, please try again.")

    cursor.close()
    conn.close()
    print("Thank you for using COVISAFE. Goodbye!")


if __name__ == "__main__":
    main()
