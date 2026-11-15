"""
TSIS 1 — PhoneBook: extended contact management.

Builds on Practice 7 (console + CSV) and Practice 8 (functions/procedures).
New here: several phones per contact, e-mail, birthday, groups, filtering,
sorting, paging loop, JSON/CSV import and export.

SQL that lives in the database:  schema.sql, procedures.sql
Python only asks the user, calls the database and prints.
"""
import csv
import json
import re
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import psycopg2

from config import load_config

HERE = Path(__file__).parent
PAGE_SIZE = 5
PHONE_TYPES = ("home", "work", "mobile")
PHONE_RE = re.compile(r"^\+?[0-9]{10,15}$")      # same rule as is_valid_phone() in SQL
SORTS = {"1": "name", "2": "birthday", "3": "date"}

# One query shape for every list on screen:
# id, first_name, last_name, email, birthday, group, phones
ROW_SELECT = """
    SELECT c.id, c.first_name, c.last_name, c.email, c.birthday, g.name,
           (SELECT string_agg(ph.phone || ' (' || ph.type || ')', ', ' ORDER BY ph.id)
            FROM phones AS ph WHERE ph.contact_id = c.id)
    FROM contacts AS c
    LEFT JOIN groups AS g ON g.id = c.group_id
"""
# The lowercase "First Last" of a contact, used to detect duplicates
FIND_BY_NAME = """
    SELECT id FROM contacts
    WHERE lower(trim(first_name || ' ' || COALESCE(last_name, ''))) = lower(%s)
    ORDER BY id LIMIT 1
"""


# ---------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------
def run(sql, params=None, fetch=None):
    """Run one SQL statement; print database errors instead of crashing.

    fetch=None -> True when it worked, "one" -> one row, "all" -> all rows.
    On a database error: print the message and return None.
    Pass params=None for the .sql files (they contain '%').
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
        print("Database error:", error.diag.message_primary or error)
        return None
    finally:
        conn.close()


@contextmanager
def transaction():
    """One connection, one transaction: everything inside commits together,
    or rolls back if the database complains. Yields a cursor (None on error)."""
    conn = psycopg2.connect(**load_config())
    try:
        with conn:
            with conn.cursor() as cur:
                yield cur
    except psycopg2.Error as error:
        print("Database error (nothing was saved):", error.diag.message_primary or error)
    finally:
        conn.close()


def setup():
    """Create/upgrade the tables, then load all functions and procedures."""
    for name in ("schema.sql", "procedures.sql"):
        run((HERE / name).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------
# Small input / output helpers
# ---------------------------------------------------------------------
def print_rows(rows):
    if not rows:
        print("No contacts found.")
        return
    for id_, first, last, email, birthday, group, phones in rows:
        name = f"{first} {last or ''}".strip()
        print(f"{id_:>3} | {name} | {email or '-'} | {birthday or '-'} | "
              f"{group or '-'} | {phones or 'no phones'}")


def parse_date(text):
    """'' -> None, '2005-03-14' -> date, anything else -> ValueError."""
    text = (text or "").strip()
    return date.fromisoformat(text) if text else None


def ask_date(prompt):
    while True:
        try:
            return parse_date(input(prompt))
        except ValueError:
            print("Use the format YYYY-MM-DD (or leave empty).")


def ask_sort():
    print("Sort by: 1) name  2) birthday  3) date added")
    return SORTS.get(input("> ").strip(), "name")     # anything else -> name


def ask_group(allow_empty=True, allow_new=False):
    """Show the groups and let the user type a name or a number."""
    rows = run("SELECT name FROM groups ORDER BY id", fetch="all") or []
    names = [r[0] for r in rows]
    print("Groups:", ", ".join(f"{i}) {n}" for i, n in enumerate(names, 1)))
    while True:
        answer = input("Group (name or number" + (", empty = any" if allow_empty else "") + "): ").strip()
        if not answer:
            if allow_empty:
                return None
            continue
        if answer.isdigit() and 1 <= int(answer) <= len(names):
            return names[int(answer) - 1]
        for n in names:
            if n.lower() == answer.lower():
                return n
        if allow_new:
            return answer                      # move_to_group creates it
        print("No such group.")


# ---------------------------------------------------------------------
# 3.2  Search, filter, sort, paged navigation
# ---------------------------------------------------------------------
def browse_pages(group=None, sort="name"):
    """next / prev / quit loop on top of get_contacts_page() from Practice 8."""
    page = 0
    while True:
        # ask for one row too many: that tells us whether a next page exists
        rows = run("SELECT * FROM get_contacts_page(%s, %s, %s, %s)",
                   (PAGE_SIZE + 1, page * PAGE_SIZE, sort, group), fetch="all")
        if rows is None:
            return
        has_next = len(rows) > PAGE_SIZE
        label = f"group: {group}" if group else "all groups"
        print(f"\n--- Page {page + 1} ({label}, sorted by {sort}) ---")
        print_rows(rows[:PAGE_SIZE])

        choice = input("n = next, p = previous, q = quit: ").strip().lower()
        if choice == "n":
            if has_next:
                page += 1
            else:
                print("This is the last page.")
        elif choice == "p":
            if page > 0:
                page -= 1
            else:
                print("This is the first page.")
        elif choice == "q":
            return


def browse_all():
    browse_pages(None, ask_sort())


def filter_by_group():
    group = ask_group(allow_empty=False)
    browse_pages(group, ask_sort())


def search_by_email():
    part = input("Part of an e-mail (e.g. gmail): ").strip()
    if not part:
        return
    rows = run(ROW_SELECT + " WHERE c.email ILIKE %s ORDER BY c.id", (f"%{part}%",), fetch="all")
    print_rows(rows)


def search_everything():
    query = input("Search name, e-mail or any phone: ").strip()
    if query:
        print_rows(run("SELECT * FROM search_contacts(%s)", (query,), fetch="all"))


# ---------------------------------------------------------------------
# Saving a contact (used by "add", JSON import and CSV import)
#   rec = {"first_name", "last_name", "email", "birthday" (date|None),
#          "group" (name|None), "phones": [(phone, type), ...]}
# ---------------------------------------------------------------------
def set_group(cur, contact_id, group_name):
    """Put a contact into a group, creating the group when needed."""
    if not group_name:
        cur.execute("UPDATE contacts SET group_id = NULL WHERE id = %s", (contact_id,))
        return
    cur.execute("SELECT id FROM groups WHERE lower(name) = lower(%s)", (group_name,))
    row = cur.fetchone()
    if row is None:
        cur.execute("INSERT INTO groups (name) VALUES (%s) RETURNING id", (group_name,))
        row = cur.fetchone()
    cur.execute("UPDATE contacts SET group_id = %s WHERE id = %s", (row[0], contact_id))


def add_phones(cur, contact_id, phones):
    for phone, ptype in phones:
        cur.execute("INSERT INTO phones (contact_id, phone, type) VALUES (%s, %s, %s) "
                    "ON CONFLICT (contact_id, phone) DO NOTHING", (contact_id, phone, ptype))


def save_contact(cur, rec, overwrite_id=None):
    """Insert a new contact, or (overwrite_id given) replace an existing one
    completely: fields, group and phones."""
    if overwrite_id is None:
        cur.execute("INSERT INTO contacts (first_name, last_name, email, birthday) "
                    "VALUES (%s, %s, %s, %s) RETURNING id",
                    (rec["first_name"], rec["last_name"], rec["email"], rec["birthday"]))
        contact_id = cur.fetchone()[0]
    else:
        contact_id = overwrite_id
        cur.execute("UPDATE contacts SET first_name = %s, last_name = %s, email = %s, birthday = %s "
                    "WHERE id = %s",
                    (rec["first_name"], rec["last_name"], rec["email"], rec["birthday"], contact_id))
        cur.execute("DELETE FROM phones WHERE contact_id = %s", (contact_id,))
    set_group(cur, contact_id, rec["group"])
    add_phones(cur, contact_id, rec["phones"])
    return contact_id


def full_name(rec):
    return f"{rec['first_name']} {rec['last_name'] or ''}".strip()


# ---------------------------------------------------------------------
# Console: add contact / add phone / move to group / delete
# ---------------------------------------------------------------------
def add_contact():
    first = input("First name: ").strip()
    if not first:
        print("First name is required.")
        return
    rec = {
        "first_name": first,
        "last_name": input("Last name (optional): ").strip() or None,
        "email": input("E-mail (optional): ").strip() or None,
        "birthday": ask_date("Birthday YYYY-MM-DD (optional): "),
        "group": ask_group(allow_empty=True),
        "phones": [],
    }
    print("Phones: enter a number, then its type. Empty number to finish.")
    while True:
        phone = input("  Phone (e.g. +77011112233): ").strip()
        if not phone:
            break
        ptype = input(f"  Type {'/'.join(PHONE_TYPES)} [mobile]: ").strip().lower() or "mobile"
        if not PHONE_RE.match(phone):
            print("  Invalid phone, not added.")
        elif ptype not in PHONE_TYPES:
            print("  Unknown type, not added.")
        else:
            rec["phones"].append((phone, ptype))

    with transaction() as cur:
        cur.execute(FIND_BY_NAME, (full_name(rec).lower(),))
        if cur.fetchone():
            print(f"A contact called {full_name(rec)} already exists. "
                  "Use import (JSON) with overwrite to replace it.")
            return
        save_contact(cur, rec)
        print(f"Saved {full_name(rec)} with {len(rec['phones'])} phone(s).")


def add_phone_menu():
    name = input("Contact name: ").strip()
    phone = input("New phone: ").strip()
    ptype = input(f"Type ({'/'.join(PHONE_TYPES)}): ").strip().lower()
    if run("CALL add_phone(%s, %s, %s)", (name, phone, ptype)):
        print(f"Added {phone} ({ptype}) to {name}.")


def move_to_group_menu():
    name = input("Contact name: ").strip()
    group = ask_group(allow_empty=False, allow_new=True)
    if run("CALL move_to_group(%s, %s)", (name, group)):
        print(f"{name} is now in group {group}.")


def delete():
    value = input("First name or phone to delete: ").strip()
    row = run("CALL delete_contact(%s, NULL)", (value,), fetch="one")
    if row is not None:
        print(f"Deleted {row[0]} contact(s).")


# ---------------------------------------------------------------------
# 3.3  Export / import
# ---------------------------------------------------------------------
def export_json():
    default = HERE / "contacts_export.json"
    path = Path(input(f"File to write [{default.name}]: ").strip() or default)

    contacts = run("SELECT c.id, c.first_name, c.last_name, c.email, c.birthday, g.name, c.created_at "
                   "FROM contacts AS c LEFT JOIN groups AS g ON g.id = c.group_id ORDER BY c.id",
                   fetch="all")
    phones = run("SELECT contact_id, phone, type FROM phones ORDER BY id", fetch="all")
    if contacts is None or phones is None:
        return

    by_contact = {}
    for contact_id, phone, ptype in phones:
        by_contact.setdefault(contact_id, []).append({"phone": phone, "type": ptype})

    data = [{
        "first_name": first,
        "last_name": last,
        "email": email,
        "birthday": birthday.isoformat() if birthday else None,
        "group": group,
        "phones": by_contact.get(id_, []),
        "date_added": added.isoformat(timespec="seconds"),
    } for id_, first, last, email, birthday, group, added in contacts]

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Exported {len(data)} contact(s) to {path}")


def record_from_json(item):
    """Turn one JSON object into a rec. Raises ValueError with a readable
    message when the data is wrong. Phones with problems are reported in
    rec['warnings'] and skipped; the rest of the contact is still imported."""
    first = (item.get("first_name") or "").strip()
    if not first:
        raise ValueError("first_name is missing")
    rec = {
        "first_name": first,
        "last_name": (item.get("last_name") or "").strip() or None,
        "email": (item.get("email") or "").strip() or None,
        "birthday": parse_date(item.get("birthday")),     # ValueError if malformed
        "group": (item.get("group") or "").strip() or None,
        "phones": [],
        "warnings": [],
    }
    for p in item.get("phones") or []:
        phone = str(p.get("phone", "")).strip()
        ptype = str(p.get("type") or "mobile").strip().lower()
        if not PHONE_RE.match(phone):
            rec["warnings"].append(f"phone {phone!r} is invalid, skipped")
        elif ptype not in PHONE_TYPES:
            rec["warnings"].append(f"phone type {ptype!r} is unknown, skipped {phone}")
        else:
            rec["phones"].append((phone, ptype))
    return rec


def ask_duplicate(name, remembered):
    """Ask skip/overwrite. 'sa' / 'oa' = the same answer for all the next duplicates."""
    if remembered:
        return remembered, remembered
    while True:
        answer = input(f"'{name}' already exists. [s]kip / [o]verwrite "
                       "(sa / oa = same answer for all): ").strip().lower()
        if answer in ("s", "o"):
            return answer, None
        if answer in ("sa", "oa"):
            return answer[0], answer[0]


def import_json():
    default = HERE / "contacts_export.json"
    path = Path(input(f"JSON file to read [{default.name}]: ").strip() or default)
    try:
        with open(path, encoding="utf-8") as f:
            items = json.load(f)
        if not isinstance(items, list):
            raise ValueError("the file must contain a list of contacts")
    except (OSError, ValueError) as error:          # json errors are ValueErrors
        print("Can't read the file:", error)
        return

    records, problems = [], []
    for n, item in enumerate(items, 1):
        try:
            records.append(record_from_json(item))
        except (ValueError, AttributeError) as error:
            problems.append(f"contact #{n}: {error}")

    added = overwritten = skipped = 0
    remembered = None
    with transaction() as cur:
        for rec in records:
            cur.execute(FIND_BY_NAME, (full_name(rec).lower(),))
            existing = cur.fetchone()
            if existing:
                answer, remembered = ask_duplicate(full_name(rec), remembered)
                if answer == "s":
                    skipped += 1
                    continue
                save_contact(cur, rec, overwrite_id=existing[0])
                overwritten += 1
            else:
                save_contact(cur, rec)
                added += 1
            problems += [f"{full_name(rec)}: {w}" for w in rec["warnings"]]
        print(f"Import done: {added} added, {overwritten} overwritten, {skipped} skipped.")
    if problems:
        print("Problems:")
        for p in problems:
            print("  -", p)


def import_csv():
    """CSV columns: first_name,last_name,phone,phone_type,email,birthday,group
    Rows with the same name are the SAME contact (one phone per row).
    A contact that is already in the database is not replaced: the row only
    adds its phone and fills e-mail / birthday / group where they were empty."""
    default = HERE / "contacts.csv"
    path = Path(input(f"CSV file to read [{default.name}]: ").strip() or default)
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except OSError as error:
        print("Can't read the file:", error)
        return

    saved, bad = 0, []
    with transaction() as cur:
        for line, row in enumerate(rows, 2):             # line 1 is the header
            first = (row.get("first_name") or "").strip()
            last = (row.get("last_name") or "").strip() or None
            phone = (row.get("phone") or "").strip()
            ptype = (row.get("phone_type") or "").strip().lower() or "mobile"
            email = (row.get("email") or "").strip() or None
            group = (row.get("group") or "").strip() or None
            try:
                birthday = parse_date(row.get("birthday"))
            except ValueError:
                bad.append(f"line {line}: {first}: bad birthday {row.get('birthday')!r}")
                continue
            if not first:
                bad.append(f"line {line}: (empty name)")
                continue
            if phone and not PHONE_RE.match(phone):
                bad.append(f"line {line}: {first}: {phone} (invalid phone)")
                continue
            if phone and ptype not in PHONE_TYPES:
                bad.append(f"line {line}: {first}: unknown phone type {ptype!r}")
                continue

            rec = {"first_name": first, "last_name": last, "email": email,
                   "birthday": birthday, "group": group,
                   "phones": [(phone, ptype)] if phone else []}
            cur.execute(FIND_BY_NAME, (full_name(rec).lower(),))
            existing = cur.fetchone()
            if existing is None:
                save_contact(cur, rec)
            else:                                        # merge, never overwrite
                cid = existing[0]
                cur.execute("UPDATE contacts SET email = COALESCE(email, %s), "
                            "birthday = COALESCE(birthday, %s) WHERE id = %s",
                            (email, birthday, cid))
                if group:
                    cur.execute("SELECT group_id FROM contacts WHERE id = %s", (cid,))
                    if cur.fetchone()[0] is None:
                        set_group(cur, cid, group)
                add_phones(cur, cid, rec["phones"])
            saved += 1
        print(f"Processed {len(rows)} row(s), {saved} saved.")
    if bad:
        print("Not saved (incorrect data):")
        for item in bad:
            print("  -", item)


# ---------------------------------------------------------------------
# Menu
# ---------------------------------------------------------------------
def main():
    setup()
    actions = {
        "1": browse_all,
        "2": filter_by_group,
        "3": search_by_email,
        "4": search_everything,
        "5": add_contact,
        "6": add_phone_menu,
        "7": move_to_group_menu,
        "8": delete,
        "9": export_json,
        "10": import_json,
        "11": import_csv,
    }
    while True:
        print("\n--- PhoneBook (TSIS 1) ---")
        print(" 1) Browse pages (choose sort)")
        print(" 2) Filter by group")
        print(" 3) Search by e-mail")
        print(" 4) Search name / e-mail / any phone")
        print(" 5) Add a contact")
        print(" 6) Add a phone to a contact")
        print(" 7) Move a contact to a group")
        print(" 8) Delete by first name or phone")
        print(" 9) Export to JSON")
        print("10) Import from JSON")
        print("11) Import from CSV")
        print(" 0) Exit")
        choice = input("> ").strip()
        if choice == "0":
            print("Bye!")
            break
        action = actions.get(choice)
        if action:
            action()
        else:
            print("Please choose 0-11.")


if __name__ == "__main__":
    main()
