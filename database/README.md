# MediCare database (SQLite)

Everything about the database is in this folder.

```
database/
├── medicare.db              <- the database file the website uses (created by setup_database.py)
├── setup_database.py        <- builds medicare.db from the SQL files   (python setup_database.py --reset)
├── view_database.py         <- look inside the database from the terminal
├── sql/
│   ├── 1_django_system_tables.sql   login tables (users, passwords, tokens) - do not edit
│   ├── 2_hospital_tables.sql        the hospital tables the website reads and writes
│   ├── 3_proposal_views.sql         the 14 tables of your proposal (Patient, Doctor ... Cashier)
│   ├── 4_sample_data.sql            Pakistani sample data (patients, doctors, bills ...)
│   └── 5_useful_queries.sql         the proposal's optional features + workflow as ready SQL
└── docs/
    ├── er_diagram.png               ER diagram for your report / viva
    └── er_diagram.mmd               same diagram as text (editable)
```

## How the website is connected to the database

```
Browser (HTML/CSS/JS)  --->  Django API (backend/)  --->  database/medicare.db
   frontend/                  backend/hospital/models.py     (SQLite)
```

* The website pages never touch the database directly. They call the API (`frontend/js/api.js`).
* The API (Django) reads and writes `database/medicare.db`. The connection is one setting in
  `backend/config/settings.py` (`DATABASES`), which points to `database/medicare.db`.
* So: add a patient / appointment / payment on the website, and the row is saved in `medicare.db`.

## Your proposal's 14 tables

The website's tables are called `hospital_patient`, `hospital_doctor` ... (that is how the backend
names them). `3_proposal_views.sql` creates **views** with the exact names and columns from your
proposal, so you can show them in your viva:

```sql
SELECT * FROM Patient;      -- Patient_ID, Name, Age, Gender, Phone, Address
SELECT * FROM Doctor;       -- Doctor_ID, Department_ID, Name, Specialization, Phone, Salary
```

| # | Proposal table | Real table(s) behind it | Notes |
|---|---|---|---|
| 1 | Patient | hospital_patient | Age is calculated from date of birth |
| 2 | Doctor | hospital_doctor + auth_user | name and login come from auth_user |
| 3 | Department | hospital_department | |
| 4 | Appointment | hospital_appointment | |
| 5 | Room | hospital_room | `status` = Availability_Status |
| 6 | Admission | hospital_admission | has Doctor, Nurse and Room |
| 7 | Prescription | hospital_prescription + hospital_prescriptionitem | one row per medicine |
| 8 | Bill | hospital_bill (+ hospital_billitem) | |
| 9 | Payment | hospital_payment | has Cashier_ID |
| 10 | Nurse | hospital_nurse | |
| 11 | Medicine | hospital_medicine | `quantity` = Stock_Quantity |
| 12 | Admin | auth_user (superusers) + accounts_adminprofile | password is stored hashed |
| 13 | Staff | hospital_staff | every role except Cashier |
| 14 | Cashier | hospital_staff where role = 'Cashier' | |

Three columns from the proposal were **added** to the website: `Doctor.Salary`, `Admission.Nurse_ID`,
`Payment.Cashier_ID` (and Admin `Phone`). They now also appear in the admin portal forms
(Doctors, Admissions, Payments).

## Everyday commands

Run these inside the `database` folder.

| I want to... | Command |
|---|---|
| Create the database | `python setup_database.py` (the backend start file does this for you the first time) |
| Throw everything away and start again | `python setup_database.py --reset` |
| Start with empty tables (no sample data) | `python setup_database.py --reset --empty` |
| See the 14 tables | `python view_database.py` |
| See one table | `python view_database.py Patient` |
| Run my own query | `python view_database.py "SELECT Name, Age FROM Patient WHERE Age > 40"` |

For a visual way to browse and edit, install the free **DB Browser for SQLite**, then open
`database/medicare.db`. Close the website's backend window before editing in it.

## Logins in the sample data

* Admin: `noor` / `noor123`  or  `zainab` / `zainab12`
* Doctors: `imran`, `farah`, `bilal`, `sana`, `doctor1` / `Doctor#12345`

## Good to know

* Dates in the sample data are relative to the day you build the database (for example "3 days ago"),
  so the dashboard always looks current.
* If you later change a model in `backend/hospital/models.py`, Django needs a migration
  (`python manage.py makemigrations` then `migrate`). Then re-run `setup_database.py --reset`
  only if you want a fresh file; the SQL files in `sql/` would need the new column added too.
