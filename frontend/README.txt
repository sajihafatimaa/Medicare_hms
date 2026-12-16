MediCare Hospital Management System - Frontend

QUICK START
  Double-click start_all.bat in the project root, or run backend\start_backend.bat and open:
    http://127.0.0.1:8000/

UNIFIED LOGIN
  Open pages/login.html and sign in with email and password.
  The backend automatically identifies Admin, Doctor, or Patient and redirects to:
    - portal/dashboard.html   (Admin Portal)
    - doctor/dashboard.html   (Doctor Terminal)
    - patient/dashboard.html  (Patient Terminal: Appointment Status, Bills, Prescriptions)

PUBLIC PAGES
  - index.html                  Home & quick booking
  - pages/departments.html      Departments catalog
  - pages/our-doctors.html      Doctors catalog & department filter
  - pages/book-appointment.html Real-time slot checking & appointment booking
  - pages/contact.html          Contact form (persisted to database)
  - pages/patient-register.html Patient self-registration

KEY JS FILES
  - js/api.js               Centralized API client, token auth, password validation
  - js/portal.js            Admin Portal engine (with human-readable foreign-key dropdowns)
  - js/doctor-dashboard.js  Doctor Terminal workflows (appointments, clinical notes, admissions, prescriptions)
  - js/patient.js           Patient Terminal (Appointment Status, Bills, Prescriptions)
  - js/public-doctors.js    Public catalog & slot-checked booking
