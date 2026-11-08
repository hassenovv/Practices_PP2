"""
Practice 8 — PhoneBook with PostgreSQL functions & stored procedures.

The SQL logic now lives INSIDE the database (functions.sql, procedures.sql).
Python only:  1) asks the user,  2) calls the function/procedure,  3) prints.

  Functions  → called with  SELECT * FROM name(...)
  Procedures → called with  CALL name(...)
"""
import csv
from pathlib import Path

import psycopg2

from config import load_config

HERE = Path(__file__).parent   # the folder this file is in
PAGE_SIZE = 3                  # contacts per page (task 4)


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def run(sql, params=None, fetch=None):
    """Run one SQL statement and handle errors in one place.

    params=None matters: when params are given, psycopg2 treats every "%"
    in the SQL as a placeholder. The .sql files contain '%' (for ILIKE),
    so they must be run with params=None.

    fetch=None  -> return True when it worked
    fetch="one" -> return one row   (cur.fetchone)
    fetch="all" -> return all rows  (cur.fetchall)
    On a database error: print the message and return None.
    """
    conn = psycopg2.connect(**load_config())
    try:
        with conn:                      # commit if OK, rollback on error
            with conn.cursor() as cur:
                cur.execute(sql, params)
                if fetch == "one":
                    return cur.fetchone()
                if fetch == "all":
                    return cur.fetchall()
                return True
    except psycopg2.Error as error:
        # diag.message_primary is the clean message, e.g. "Invalid phone: abc"
        print("Database error:", error.diag.message_primary or error)
        return None
    finally:
        conn.close()                    # always hang up


def print_rows(rows):
    if not rows:
        print("No contacts found.")
        return
    for id_, first, last, phone in rows:
        print(f"{id_:>3} | {first} {last or ''} | {phone}")


def setup():
    """Create the table (from Practice 7) and load all functions/procedures."""
    run("""
        CREATE TABLE IF NOT EXISTS phonebook (
            id         SERIAL PRIMARY KEY,
            first_name VARCHAR(50) NOT NULL,
            last_name  VARCHAR(50),
            phone      VARCHAR(20) NOT NULL UNIQUE
        )
    """)
    # functions.sql first: procedures.sql uses is_valid_phone() from it
    for name in ("functions.sql", "procedures.sql"):
        run((HERE / name).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------
# Task 1 — function: search by pattern (name, surname or phone)
# ---------------------------------------------------------------------
def search():
    pattern = input("Part of name, surname or phone: ").strip()
    print_rows(run("SELECT * FROM search_contacts(%s)", (pattern,), fetch="all"))


# ---------------------------------------------------------------------
# Task 2 — procedure: insert, or update the phone if the user exists
# ---------------------------------------------------------------------
def add_or_update():
    name = input("Name: ").strip()
    phone = input("Phone (e.g. +77011112233): ").strip()
    if run("CALL upsert_contact(%s, %s)", (name, phone)):
        print(f"Saved: {name} → {phone}")
    # on error (e.g. "Invalid phone: abc") run() has already printed the message


# ---------------------------------------------------------------------
# Task 3 — procedure: insert many users, get back the invalid ones
# ---------------------------------------------------------------------
def bulk_insert(names, phones):
    """Send two Python lists to the procedure. psycopg2 turns a Python list
    into a PostgreSQL ARRAY automatically."""
    # The 3rd argument (NULL) is the INOUT parameter: the procedure fills it
    # with the invalid rows, and CALL returns it as one row → fetch="one".
    row = run("CALL bulk_insert_contacts(%s, %s, NULL)", (names, phones), fetch="one")
    if row is None:
        return
    invalid = row[0]                     # a Python list, e.g. ['Bad: 12ab (invalid phone)']
    print(f"Processed {len(names)} row(s), {len(names) - len(invalid)} saved.")
    if invalid:
        print("Not saved (incorrect data):")
        for item in invalid:
            print("  -", item)


def bulk_from_console():
    print("Type one contact per line as:  name phone   (empty line to finish)")
    names, phones = [], []
    while True:
        line = input("> ").strip()
        if not line:
            break
        parts = line.split()
        names.append(parts[0])
        phones.append(parts[1] if len(parts) > 1 else "")   # missing phone → invalid
    if names:
        bulk_insert(names, phones)


def bulk_from_csv(path=HERE / "contacts.csv"):
    names, phones = [], []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            names.append(row["first_name"])
            phones.append(row["phone"])
    bulk_insert(names, phones)


# ---------------------------------------------------------------------
# Task 4 — function: pagination with LIMIT / OFFSET
# ---------------------------------------------------------------------
def browse_pages():
    page = 0
    while True:
        offset = page * PAGE_SIZE           # page 0 → skip 0, page 1 → skip 3, ...
        rows = run("SELECT * FROM get_contacts_page(%s, %s)", (PAGE_SIZE, offset), fetch="all")
        if rows is None:
            return
        print(f"\n--- Page {page + 1} ---")
        print_rows(rows)
        choice = input("n = next, p = previous, q = back to menu: ").strip().lower()
        if choice == "n" and len(rows) == PAGE_SIZE:
            page += 1
        elif choice == "p" and page > 0:
            page -= 1
        elif choice == "q":
            return


# ---------------------------------------------------------------------
# Task 5 — procedure: delete by username or phone
# ---------------------------------------------------------------------
def delete():
    value = input("Username or phone to delete: ").strip()
    row = run("CALL delete_contact(%s, NULL)", (value,), fetch="one")
    if row is not None:
        print(f"Deleted {row[0]} contact(s).")


# ---------------------------------------------------------------------
# Menu
# ---------------------------------------------------------------------
def main():
    setup()
    actions = {
        "1": search,
        "2": add_or_update,
        "3": bulk_from_console,
        "4": bulk_from_csv,
        "5": browse_pages,
        "6": delete,
    }
    while True:
        print("\n--- PhoneBook (Practice 8) ---")
        print("1) Search by pattern          [function]")
        print("2) Add or update a contact    [procedure]")
        print("3) Add many from console      [procedure]")
        print("4) Add many from CSV          [procedure]")
        print("5) Browse pages               [function]")
        print("6) Delete by name or phone    [procedure]")
        print("0) Exit")
        choice = input("> ").strip()
        if choice == "0":
            print("Bye!")
            break
        action = actions.get(choice)
        if action:
            action()
        else:
            print("Please choose 0-6.")


if __name__ == "__main__":
    main()
