"""
MediCare - look inside the database without installing anything.

    python view_database.py                       shows the 14 proposal tables (first rows of each)
    python view_database.py Patient               shows one table
    python view_database.py "SELECT * FROM Doctor WHERE Salary > 300000"     runs your own query
"""
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.environ.get("MEDICARE_DB_FILE", os.path.join(HERE, "medicare.db"))
TABLES = ["Patient", "Doctor", "Department", "Appointment", "Room", "Admission", "Prescription",
          "Bill", "Payment", "Nurse", "Medicine", "Admin", "Staff", "Cashier"]


def show(conn, sql, limit=None):
    cur = conn.execute(sql)
    headers = [d[0] for d in cur.description]
    rows = cur.fetchall()
    shown = rows if limit is None else rows[:limit]
    text = [[("" if v is None else str(v)) for v in row] for row in shown]
    widths = [max([len(h)] + [len(r[i]) for r in text]) for i, h in enumerate(headers)]
    widths = [min(w, 38) for w in widths]
    line = lambda cells: " | ".join(c[:w].ljust(w) for c, w in zip(cells, widths))
    print(line(headers))
    print("-+-".join("-" * w for w in widths))
    for r in text:
        print(line(r))
    if limit is not None and len(rows) > limit:
        print("... %d more row(s)" % (len(rows) - limit))
    print()


def main():
    if not os.path.exists(DB_FILE):
        print("medicare.db not found. Run:  python setup_database.py")
        return 1
    conn = sqlite3.connect(DB_FILE)
    args = sys.argv[1:]
    if not args:
        for t in TABLES:
            total = conn.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
            print("=== %s  (%d rows) ===" % (t, total))
            show(conn, "SELECT * FROM %s" % t, limit=3)
    else:
        q = " ".join(args)
        show(conn, q if q.lower().lstrip().startswith(("select", "with", "pragma")) else "SELECT * FROM " + q)
    return 0


if __name__ == "__main__":
    sys.exit(main())
