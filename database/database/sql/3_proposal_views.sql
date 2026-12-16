

























DROP VIEW IF EXISTS Patient;  DROP VIEW IF EXISTS Doctor;   DROP VIEW IF EXISTS Department;
DROP VIEW IF EXISTS Appointment; DROP VIEW IF EXISTS Room;   DROP VIEW IF EXISTS Admission;
DROP VIEW IF EXISTS Prescription; DROP VIEW IF EXISTS Bill;  DROP VIEW IF EXISTS Payment;
DROP VIEW IF EXISTS Nurse;    DROP VIEW IF EXISTS Medicine;  DROP VIEW IF EXISTS Admin;
DROP VIEW IF EXISTS Staff;    DROP VIEW IF EXISTS Cashier;


CREATE VIEW Patient AS
SELECT  id                                        AS Patient_ID,
        TRIM(first_name || ' ' || last_name)      AS Name,
        CASE WHEN date_of_birth IS NULL THEN NULL
             ELSE CAST((julianday('now') - julianday(date_of_birth)) / 365.25 AS INTEGER) END AS Age,
        gender                                    AS Gender,
        phone                                     AS Phone,
        address                                   AS Address
FROM    hospital_patient;


CREATE VIEW Doctor AS
SELECT  d.id                                         AS Doctor_ID,
        d.department_id                              AS Department_ID,
        TRIM(u.first_name || ' ' || u.last_name)     AS Name,
        d.specialization                             AS Specialization,
        d.phone                                      AS Phone,
        d.salary                                     AS Salary
FROM    hospital_doctor d
JOIN    auth_user u ON u.id = d.user_id;


CREATE VIEW Department AS
SELECT  id    AS Department_ID,
        name  AS Department_Name,
        location AS Location
FROM    hospital_department;


CREATE VIEW Appointment AS
SELECT  id               AS Appointment_ID,
        patient_id       AS Patient_ID,
        doctor_id        AS Doctor_ID,
        appointment_date AS Appointment_Date,
        appointment_time AS Appointment_Time,
        status           AS Status
FROM    hospital_appointment;


CREATE VIEW Room AS
SELECT  id          AS Room_ID,
        room_number AS Room_Number,
        room_type   AS Room_Type,
        status      AS Availability_Status
FROM    hospital_room;


CREATE VIEW Admission AS
SELECT  id             AS Admission_ID,
        patient_id     AS Patient_ID,
        doctor_id      AS Doctor_ID,
        nurse_id       AS Nurse_ID,
        room_id        AS Room_ID,
        date(admission_date) AS Admission_Date,
        date(discharge_date) AS Discharge_Date
FROM    hospital_admission;


CREATE VIEW Prescription AS
SELECT  p.id            AS Prescription_ID,
        p.patient_id    AS Patient_ID,
        p.doctor_id     AS Doctor_ID,
        i.medicine_id   AS Medicine_ID,
        m.name          AS Medicine_Name,
        i.dosage        AS Dosage,
        TRIM(i.frequency || ' for ' || i.duration_days || ' day(s). ' || i.instructions) AS Instructions,
        date(p.created_at) AS Prescription_Date
FROM    hospital_prescription p
JOIN    hospital_prescriptionitem i ON i.prescription_id = p.id
JOIN    hospital_medicine m         ON m.id = i.medicine_id;


CREATE VIEW Bill AS
SELECT  id             AS Bill_ID,
        patient_id     AS Patient_ID,
        admission_id   AS Admission_ID,
        appointment_id AS Appointment_ID,
        total_amount   AS Total_Amount,
        date(created_at) AS Bill_Date
FROM    hospital_bill;



CREATE VIEW Payment AS
SELECT  p.id           AS Payment_ID,
        p.bill_id      AS Bill_ID,
        p.cashier_id   AS Cashier_ID,
        p.amount       AS Amount_Paid,
        p.payment_date AS Payment_Date,
        p.method       AS Payment_Method,
        CASE b.status WHEN 'Paid' THEN 'Completed' ELSE 'Partial' END AS Payment_Status
FROM    hospital_payment p
JOIN    hospital_bill b ON b.id = p.bill_id;


CREATE VIEW Nurse AS
SELECT  id                                   AS Nurse_ID,
        TRIM(first_name || ' ' || last_name) AS Name,
        phone                                AS Phone,
        gender                               AS Gender,
        salary                               AS Salary
FROM    hospital_nurse;


CREATE VIEW Medicine AS
SELECT  id       AS Medicine_ID,
        name     AS Medicine_Name,
        price    AS Price,
        quantity AS Stock_Quantity,
        expiry_date AS Expiry_Date
FROM    hospital_medicine;


CREATE VIEW Admin AS
SELECT  u.id                                  AS Admin_ID,
        TRIM(u.first_name || ' ' || u.last_name) AS Name,
        COALESCE(a.phone, '')                 AS Phone,
        u.email                               AS Email,
        u.username                            AS Username,
        '(hashed - not shown)'                AS Password
FROM    auth_user u
LEFT JOIN accounts_adminprofile a ON a.user_id = u.id
WHERE   u.is_superuser = 1;


CREATE VIEW Staff AS
SELECT  id                                   AS Staff_ID,
        TRIM(first_name || ' ' || last_name) AS Name,
        phone                                AS Phone,
        role                                 AS Job_Role,
        salary                               AS Salary
FROM    hospital_staff
WHERE   role <> 'Cashier';


CREATE VIEW Cashier AS
SELECT  id                                   AS Cashier_ID,
        TRIM(first_name || ' ' || last_name) AS Name,
        phone                                AS Phone,
        email                                AS Email,
        salary                               AS Salary
FROM    hospital_staff
WHERE   role = 'Cashier';
