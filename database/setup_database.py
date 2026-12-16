"""
MediCare - build the SQLite database.

    python setup_database.py            create medicare.db  (tables + sample data)
    python setup_database.py --reset    delete the old medicare.db and build a fresh one
    python setup_database.py --empty    tables only, no sample data

Needs only Python - nothing to install.  The SQL it runs lives in the sql/ folder:
    1_django_system_tables.sql   login tables
    2_hospital_tables.sql        the hospital tables the website uses
    3_proposal_views.sql         the 14 proposal tables (Patient, Doctor ... Cashier)
    4_sample_data.sql            Pakistani sample data
"""
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.environ.get("MEDICARE_DB_FILE", os.path.join(HERE, "medicare.db"))
SQL_DIR = os.path.join(HERE, "sql")

STRUCTURE = ["1_django_system_tables.sql", "2_hospital_tables.sql", "3_proposal_views.sql"]
SAMPLE = ["4_sample_data.sql"]


def run_file(conn, name):
    with open(os.path.join(SQL_DIR, name), encoding="utf-8") as f:
        conn.executescript(f.read())
    print("  ran", name)


def main():
    reset = "--reset" in sys.argv
    empty = "--empty" in sys.argv

    if os.path.exists(DB_FILE):
        if not reset:
            print("medicare.db already exists, nothing was changed.")
            print("To delete it and start again run:  python setup_database.py --reset")
            return 0
        os.remove(DB_FILE)
        print("Old database deleted.")

    print("Building", DB_FILE)
    conn = sqlite3.connect(DB_FILE)
    try:
        for name in STRUCTURE + ([] if empty else SAMPLE):
            run_file(conn, name)
        conn.commit()
        problems = conn.execute("PRAGMA foreign_key_check").fetchall()
        if problems:
            print("WARNING: some rows point to records that do not exist:", problems[:5])
            return 1
        print("\nRecords created:")
        for view in ["Patient", "Doctor", "Department", "Appointment", "Room", "Admission", "Prescription",
                     "Bill", "Payment", "Nurse", "Medicine", "Admin", "Staff", "Cashier"]:
            print("  %-12s %d" % (view, conn.execute("SELECT COUNT(*) FROM %s" % view).fetchone()[0]))
    except Exception as error:
        conn.close()
        os.remove(DB_FILE)
        print("ERROR while building the database:", error)
        return 1
    conn.close()

    print("\nDone. The website will use this file automatically.")
    if not empty:
        print("Admin login : noor / noor123   (or zainab / zainab12)")
        print("Doctor login: imran, farah, bilal, sana, doctor1  /  Doctor#12345")
    return 0


if __name__ == "__main__":
    sys.exit(main())
