













SELECT * FROM Patient
WHERE  Name LIKE '%ahmed%'        
   OR  Patient_ID = 1;            


SELECT d.Doctor_ID, d.Name, d.Specialization, dep.Department_Name, d.Phone
FROM   Doctor d
JOIN   Department dep ON dep.Department_ID = d.Department_ID
WHERE  d.Specialization LIKE '%cardio%';


SELECT a.Appointment_ID, a.Appointment_Date, a.Appointment_Time,
       d.Name AS Doctor, d.Specialization, a.Status
FROM   Appointment a
JOIN   Doctor d ON d.Doctor_ID = a.Doctor_ID
WHERE  a.Patient_ID = 2
ORDER  BY a.Appointment_Date DESC;


SELECT Room_Number, Room_Type, Availability_Status
FROM   Room
WHERE  Availability_Status = 'Available'
ORDER  BY Room_Type, Room_Number;


SELECT Medicine_ID, Medicine_Name, Price, Stock_Quantity, Expiry_Date
FROM   Medicine
WHERE  Medicine_Name LIKE '%panadol%';


SELECT Payment_Date, COUNT(*) AS Payments, SUM(Amount_Paid) AS Total_Collected
FROM   Payment
WHERE  Payment_Date = date('now')
GROUP  BY Payment_Date;


SELECT strftime('%Y-%m', Payment_Date) AS Month,
       COUNT(*)         AS Payments,
       SUM(Amount_Paid) AS Total_Collected
FROM   Payment
GROUP  BY Month
ORDER  BY Month DESC;


SELECT b.Bill_ID, p.Name AS Patient, b.Total_Amount,
       COALESCE(SUM(pay.Amount_Paid), 0)                   AS Paid,
       b.Total_Amount - COALESCE(SUM(pay.Amount_Paid), 0)  AS Balance_Due
FROM   Bill b
JOIN   Patient p       ON p.Patient_ID = b.Patient_ID
LEFT JOIN Payment pay  ON pay.Bill_ID  = b.Bill_ID
GROUP  BY b.Bill_ID
HAVING Balance_Due > 0
ORDER  BY Balance_Due DESC;


SELECT pay.Payment_ID, p.Name AS Patient, pay.Bill_ID, pay.Amount_Paid,
       pay.Payment_Method, pay.Payment_Date, pay.Payment_Status
FROM   Payment pay
JOIN   Bill b    ON b.Bill_ID = pay.Bill_ID
JOIN   Patient p ON p.Patient_ID = b.Patient_ID
WHERE  pay.Payment_Status = 'Completed'
ORDER  BY pay.Payment_Date DESC;


SELECT a.Admission_ID, r.Room_Number, r.Room_Type, d.Name AS Doctor, n.Name AS Nurse,
       a.Admission_Date, COALESCE(a.Discharge_Date, 'Still admitted') AS Discharge_Date
FROM   Admission a
JOIN   Room r        ON r.Room_ID   = a.Room_ID
LEFT JOIN Doctor d   ON d.Doctor_ID = a.Doctor_ID
LEFT JOIN Nurse n    ON n.Nurse_ID  = a.Nurse_ID
WHERE  a.Patient_ID = 3
ORDER  BY a.Admission_Date DESC;







SELECT a.Appointment_ID, p.Name AS Patient, d.Name AS Doctor,
       a.Appointment_Date, a.Appointment_Time, a.Status
FROM   Appointment a
JOIN   Patient p ON p.Patient_ID = a.Patient_ID
JOIN   Doctor  d ON d.Doctor_ID  = a.Doctor_ID
ORDER  BY a.Appointment_Date DESC, a.Appointment_Time;


SELECT pr.Prescription_ID, pr.Prescription_Date, p.Name AS Patient, d.Name AS Doctor,
       pr.Medicine_Name, pr.Dosage, pr.Instructions
FROM   Prescription pr
JOIN   Patient p ON p.Patient_ID = pr.Patient_ID
JOIN   Doctor  d ON d.Doctor_ID  = pr.Doctor_ID
ORDER  BY pr.Prescription_ID;


SELECT p.Name AS Patient, r.Room_Number, r.Room_Type, d.Name AS Doctor,
       n.Name AS Nurse, a.Admission_Date
FROM   Admission a
JOIN   Patient p     ON p.Patient_ID = a.Patient_ID
JOIN   Room r        ON r.Room_ID    = a.Room_ID
LEFT JOIN Doctor d   ON d.Doctor_ID  = a.Doctor_ID
LEFT JOIN Nurse n    ON n.Nurse_ID   = a.Nurse_ID
WHERE  a.Discharge_Date IS NULL;


SELECT b.Bill_ID, p.Name AS Patient, b.Total_Amount, pay.Amount_Paid,
       pay.Payment_Method, c.Name AS Cashier, pay.Payment_Date
FROM   Bill b
JOIN   Patient p       ON p.Patient_ID = b.Patient_ID
LEFT JOIN Payment pay  ON pay.Bill_ID  = b.Bill_ID
LEFT JOIN Cashier c    ON c.Cashier_ID = pay.Cashier_ID
ORDER  BY b.Bill_ID, pay.Payment_Date;


SELECT 'Patients' AS Item, COUNT(*) AS Total FROM Patient
UNION ALL SELECT 'Doctors',      COUNT(*) FROM Doctor
UNION ALL SELECT 'Nurses',       COUNT(*) FROM Nurse
UNION ALL SELECT 'Staff',        COUNT(*) FROM Staff
UNION ALL SELECT 'Cashiers',     COUNT(*) FROM Cashier
UNION ALL SELECT 'Admins',       COUNT(*) FROM Admin
UNION ALL SELECT 'Departments',  COUNT(*) FROM Department
UNION ALL SELECT 'Appointments', COUNT(*) FROM Appointment
UNION ALL SELECT 'Rooms',        COUNT(*) FROM Room
UNION ALL SELECT 'Admissions',   COUNT(*) FROM Admission
UNION ALL SELECT 'Medicines',    COUNT(*) FROM Medicine
UNION ALL SELECT 'Bills',        COUNT(*) FROM Bill
UNION ALL SELECT 'Payments',     COUNT(*) FROM Payment;


SELECT Medicine_Name, Stock_Quantity, Expiry_Date
FROM   Medicine
WHERE  Stock_Quantity <= 15 OR Expiry_Date <= date('now', '+60 days')
ORDER  BY Stock_Quantity;
