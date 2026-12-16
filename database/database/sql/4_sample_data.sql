









INSERT INTO auth_group (id, name) VALUES (1, 'Doctor');

INSERT INTO auth_user (id, password, last_login, is_superuser, username, last_name, email, is_staff, is_active, date_joined, first_name) VALUES
(1, 'pbkdf2_sha256$1000000$mCnoor7Kq2Lw$G5xM0pIEBcNoUO3Q4OLuZmvZ96XbWbOEz3cdgmF+tjc=',  NULL, 1, 'noor',    'Fatima',   'noor@medicare.local',    1, 1, datetime('now'), 'Noor'),
(2, 'pbkdf2_sha256$1000000$mCzain4Rt9Xp$C48fiHJSPWBcERX6OqId4CvDRg+f7Jnp2dO9fP07Qsg=', NULL, 1, 'zainab',  'Raza',     'zainab@medicare.local',  1, 1, datetime('now'), 'Zainab'),
(3, 'pbkdf2_sha256$1000000$mCdoc5Vb3Nh8$YSnTOPhsTRDwGwDaA+2E/m4Re+AXaD5Nuod9qO1TIQo=',  NULL, 0, 'imran',   'Qureshi',  'imran@medicare.local',   0, 1, datetime('now'), 'Imran'),
(4, 'pbkdf2_sha256$1000000$mCdoc5Vb3Nh8$YSnTOPhsTRDwGwDaA+2E/m4Re+AXaD5Nuod9qO1TIQo=',  NULL, 0, 'farah',   'Siddiqui', 'farah@medicare.local',   0, 1, datetime('now'), 'Farah'),
(5, 'pbkdf2_sha256$1000000$mCdoc5Vb3Nh8$YSnTOPhsTRDwGwDaA+2E/m4Re+AXaD5Nuod9qO1TIQo=',  NULL, 0, 'bilal',   'Ahmed',    'bilal@medicare.local',   0, 1, datetime('now'), 'Bilal'),
(6, 'pbkdf2_sha256$1000000$mCdoc5Vb3Nh8$YSnTOPhsTRDwGwDaA+2E/m4Re+AXaD5Nuod9qO1TIQo=',  NULL, 0, 'sana',    'Malik',    'sana@medicare.local',    0, 1, datetime('now'), 'Sana'),
(7, 'pbkdf2_sha256$1000000$mCdoc5Vb3Nh8$YSnTOPhsTRDwGwDaA+2E/m4Re+AXaD5Nuod9qO1TIQo=',  NULL, 0, 'doctor1', 'Tariq',    'doctor1@medicare.local', 0, 1, datetime('now'), 'Hamza');

INSERT INTO auth_user_groups (user_id, group_id) VALUES (3,1),(4,1),(5,1),(6,1),(7,1);


INSERT INTO accounts_adminprofile (id, phone, user_id) VALUES
(1, '0321-5550101', 1),
(2, '0300-5550102', 2);


INSERT INTO hospital_department (id, created_at, updated_at, name, description, location, phone, is_active) VALUES
(1, datetime('now'), datetime('now'), 'Cardiology',       'Heart and blood-pressure care',        'Block A, 2nd Floor',  '042-111-000-101', 1),
(2, datetime('now'), datetime('now'), 'Neurology',        'Brain, nerves and spine disorders',    'Block A, 3rd Floor',  '042-111-000-102', 1),
(3, datetime('now'), datetime('now'), 'Pediatrics',       'Healthcare for infants and children',  'Block B, Ground Floor','042-111-000-103', 1),
(4, datetime('now'), datetime('now'), 'Orthopedics',      'Bones, joints and fractures',          'Block B, 1st Floor',  '042-111-000-104', 1),
(5, datetime('now'), datetime('now'), 'General Medicine', 'First consultation and check-ups',     'Block C, Ground Floor','042-111-000-105', 1),
(6, datetime('now'), datetime('now'), 'Emergency',        '24-hour emergency care',               'Main Entrance',       '042-111-000-111', 1);


INSERT INTO hospital_doctor (id, created_at, updated_at, gender, phone, specialization, qualification, experience_years, consultation_fee, salary, available_days, department_id, user_id) VALUES
(1, datetime('now'), datetime('now'), 'Male',   '0300-1110001', 'Cardiologist',       'MBBS, FCPS (Cardiology)',     15, 3000, 350000, 'Mon,Tue,Wed,Thu,Fri', 1, 3),
(2, datetime('now'), datetime('now'), 'Female', '0300-1110002', 'Neurologist',        'MBBS, FCPS (Neurology)',      12, 3500, 320000, 'Mon,Tue,Wed,Thu,Fri', 2, 4),
(3, datetime('now'), datetime('now'), 'Male',   '0300-1110003', 'Pediatrician',       'MBBS, FCPS (Pediatrics)',     10, 2000, 250000, 'Mon,Tue,Wed,Thu,Fri', 3, 5),
(4, datetime('now'), datetime('now'), 'Female', '0300-1110004', 'Orthopedic Surgeon', 'MBBS, FCPS (Orthopedics)',    14, 3000, 300000, 'Mon,Tue,Wed,Thu,Fri', 4, 6),
(5, datetime('now'), datetime('now'), 'Male',   '0300-1110005', 'General Physician',  'MBBS',                         6, 1500, 180000, 'Mon,Tue,Wed,Thu,Fri,Sat', 5, 7);


INSERT INTO hospital_nurse (id, created_at, updated_at, first_name, last_name, gender, phone, email, address, shift, salary, joining_date, is_active, department_id) VALUES
(1, datetime('now'), datetime('now'), 'Rubina',  'Kausar',  'Female', '0301-2220001', 'rubina@medicare.local',  'Gulberg, Lahore',        'Morning', 65000, '2019-03-01', 1, 1),
(2, datetime('now'), datetime('now'), 'Shazia',  'Parveen', 'Female', '0301-2220002', 'shazia@medicare.local',  'Johar Town, Lahore',     'Night',   68000, '2018-07-15', 1, 2),
(3, datetime('now'), datetime('now'), 'Nasreen', 'Akhtar',  'Female', '0301-2220003', 'nasreen@medicare.local', 'Model Town, Lahore',     'Evening', 62000, '2020-01-10', 1, 4),
(4, datetime('now'), datetime('now'), 'Saima',   'Bibi',    'Female', '0301-2220004', 'saima@medicare.local',   'Samanabad, Lahore',      'Morning', 60000, '2021-05-20', 1, 3),
(5, datetime('now'), datetime('now'), 'Adeel',   'Mushtaq', 'Male',   '0301-2220005', 'adeel@medicare.local',   'Garden Town, Lahore',    'Night',   64000, '2022-09-05', 1, 6);


INSERT INTO hospital_staff (id, created_at, updated_at, first_name, last_name, gender, phone, email, address, role, salary, joining_date, is_active, department_id) VALUES
(1, datetime('now'), datetime('now'), 'Kashif', 'Mehmood',  'Male',   '0302-3330001', 'kashif@medicare.local', 'Iqbal Town, Lahore',  'Receptionist',   45000, '2020-02-01', 1, 5),
(2, datetime('now'), datetime('now'), 'Rabia',  'Anwar',    'Female', '0302-3330002', 'rabia@medicare.local',  'Wapda Town, Lahore',  'Pharmacist',     70000, '2019-08-12', 1, 5),
(3, datetime('now'), datetime('now'), 'Tahir',  'Mahmood',  'Male',   '0302-3330003', 'tahir@medicare.local',  'Faisal Town, Lahore', 'Lab Technician', 55000, '2021-03-18', 1, 5),
(4, datetime('now'), datetime('now'), 'Waqar',  'Younas',   'Male',   '0302-3330004', 'waqar@medicare.local',  'Shadman, Lahore',     'Security',       38000, '2022-01-03', 1, NULL),
(5, datetime('now'), datetime('now'), 'Naveed', 'Akram',    'Male',   '0302-3330005', 'naveed@medicare.local', 'Cantt, Lahore',       'Cashier',        50000, '2020-06-01', 1, NULL),
(6, datetime('now'), datetime('now'), 'Amna',   'Shafique', 'Female', '0302-3330006', 'amna@medicare.local',   'Bahria Town, Lahore', 'Cashier',        52000, '2021-10-11', 1, NULL);


INSERT INTO hospital_room (id, created_at, updated_at, room_number, room_type, floor, capacity, price_per_day, status, description, department_id) VALUES
(1, datetime('now'), datetime('now'), '101',  'Private',      1, 1, 12000, 'Occupied',    'Private room with attached bath', 1),
(2, datetime('now'), datetime('now'), '102',  'Private',      1, 1, 12000, 'Available',   'Private room with attached bath', 1),
(3, datetime('now'), datetime('now'), '103',  'Semi-Private', 1, 2,  6000, 'Available',   'Two-bed room',                    4),
(4, datetime('now'), datetime('now'), '201',  'General',      2, 4,  3000, 'Available',   'General ward, four beds',         3),
(5, datetime('now'), datetime('now'), '202',  'General',      2, 4,  3000, 'Available',   'General ward, four beds',         5),
(6, datetime('now'), datetime('now'), '203',  'General',      2, 4,  3000, 'Maintenance', 'Closed for repair work',          5),
(7, datetime('now'), datetime('now'), '301',  'ICU',          3, 1, 35000, 'Occupied',    'Intensive care bed',              2),
(8, datetime('now'), datetime('now'), '302',  'ICU',          3, 1, 35000, 'Available',   'Intensive care bed',              1),
(9, datetime('now'), datetime('now'), 'E-01', 'Emergency',    0, 2,  8000, 'Available',   'Emergency observation bay',       6);


INSERT INTO hospital_patient (id, created_at, updated_at, code, first_name, last_name, gender, date_of_birth, phone, email, address, blood_group, emergency_contact_name, emergency_contact_phone, allergies, medical_history) VALUES
(1,  datetime('now','-30 days'), datetime('now'), 'PAT-00001', 'Ahmed',   'Raza',    'Male',   '1985-03-14', '0333-4440001', 'ahmed.raza@example.com',   'House 12, Street 4, Gulberg III, Lahore',       'B+',  'Sana Raza',      '0333-4440101', '',            'High blood pressure'),
(2,  datetime('now','-30 days'), datetime('now'), 'PAT-00002', 'Ayesha',  'Khan',    'Female', '1992-07-22', '0333-4440002', 'ayesha.khan@example.com',  'Flat 5, Clifton Block 2, Karachi',              'O+',  'Imran Khan',     '0333-4440102', 'Penicillin',  'Migraine'),
(3,  datetime('now','-30 days'), datetime('now'), 'PAT-00003', 'Muhammad','Tariq',   'Male',   '1968-11-05', '0333-4440003', '',                         'Satellite Town, Rawalpindi',                    'A+',  'Asif Tariq',     '0333-4440103', '',            'Diabetes, heart disease'),
(4,  datetime('now','-30 days'), datetime('now'), 'PAT-00004', 'Hassan',  'Ali',     'Male',   '2019-02-10', '0333-4440004', '',                         'Model Town, Lahore',                            'O-',  'Nadia Ali',      '0333-4440104', '',            ''),
(5,  datetime('now','-30 days'), datetime('now'), 'PAT-00005', 'Fatima',  'Noor',    'Female', '2016-09-18', '0333-4440005', '',                         'F-8, Islamabad',                                'A-',  'Noor Ahmed',     '0333-4440105', 'Dust',        'Asthma'),
(6,  datetime('now','-30 days'), datetime('now'), 'PAT-00006', 'Usman',   'Sheikh',  'Male',   '1990-01-30', '0333-4440006', 'usman.sheikh@example.com', 'Peoples Colony, Faisalabad',                    'AB+', 'Rehan Sheikh',   '0333-4440106', '',            'Epilepsy'),
(7,  datetime('now','-30 days'), datetime('now'), 'PAT-00007', 'Mariam',  'Javed',   'Female', '1998-05-09', '0333-4440007', 'mariam.javed@example.com', 'Gulgasht Colony, Multan',                      'B-',  'Javed Iqbal',    '0333-4440107', '',            ''),
(8,  datetime('now','-30 days'), datetime('now'), 'PAT-00008', 'Bilal',   'Hussain', 'Male',   '1979-12-02', '0333-4440008', '',                         'University Town, Peshawar',                     'O+',  'Shahid Hussain', '0333-4440108', '',            ''),
(9,  datetime('now','-30 days'), datetime('now'), 'PAT-00009', 'Sadia',   'Malik',   'Female', '1983-08-25', '0333-4440009', 'sadia.malik@example.com',  'Gulshan-e-Iqbal, Karachi',                      'A+',  'Tahir Malik',    '0333-4440109', '',            'Knee arthritis'),
(10, datetime('now','-30 days'), datetime('now'), 'PAT-00010', 'Kamran',  'Butt',    'Male',   '1961-04-17', '0333-4440010', '',                         'Satellite Town, Gujranwala',                    'B+',  'Naseem Butt',    '0333-4440110', 'Sulfa drugs', 'Gallstones'),
(11, datetime('now','-30 days'), datetime('now'), 'PAT-00011', 'Zainab',  'Iqbal',   'Female', '1975-10-11', '0333-4440011', 'zainab.iqbal@example.com', 'DHA Phase 5, Lahore',                          'AB-', 'Adnan Iqbal',    '0333-4440111', '',            'Hypertension'),
(12, datetime('now','-30 days'), datetime('now'), 'PAT-00012', 'Imtiaz',  'Ahmed',   'Male',   '1955-06-28', '0333-4440012', '',                         'Cantt, Sialkot',                                'O+',  'Waseem Ahmed',   '0333-4440112', '',            'Hypertension');


INSERT INTO hospital_appointment (id, created_at, updated_at, appointment_date, appointment_time, reason, status, admin_remarks, doctor_id, patient_id) VALUES
(1,  datetime('now','-10 days'), datetime('now','-9 days'), date('now','-9 days'), '10:00:00', 'Chest pain and shortness of breath', 'Completed', '', 1, 1),
(2,  datetime('now','-8 days'),  datetime('now','-7 days'), date('now','-7 days'), '11:30:00', 'Recurring migraine',                'Completed', '', 2, 2),
(3,  datetime('now','-5 days'),  datetime('now','-4 days'), date('now','-4 days'), '09:30:00', 'Palpitations and dizziness',       'Completed', '', 1, 3),
(4,  datetime('now','-5 days'),  datetime('now','-4 days'), date('now','-4 days'), '12:00:00', 'Fever and cough',                  'Completed', '', 3, 4),
(5,  datetime('now','-14 days'), datetime('now','-13 days'),date('now','-13 days'),'10:30:00', 'Breathing difficulty (asthma)',    'Completed', '', 3, 5),
(6,  datetime('now','-3 days'),  datetime('now','-2 days'), date('now','-2 days'), '15:00:00', 'Seizure episode',                  'Completed', '', 2, 6),
(7,  datetime('now','-2 days'),  datetime('now','-1 days'), date('now','-1 days'), '16:00:00', 'Seasonal flu',                     'Completed', '', 5, 7),
(8,  datetime('now','-2 days'),  datetime('now','-1 days'), date('now'),           '11:00:00', 'Knee pain follow-up',              'Approved',  '', 4, 9),
(9,  datetime('now','-1 days'),  datetime('now'),           date('now','+1 days'), '10:00:00', 'Routine heart check-up',           'Approved',  '', 1, 11),
(10, datetime('now'),            datetime('now'),           date('now','+2 days'), '12:30:00', 'Headache and dizziness',           'Pending',   '', 2, 12),
(11, datetime('now'),            datetime('now'),           date('now','+5 days'), '11:30:00', 'Follow-up visit',                  'Pending',   '', 2, 2),
(12, datetime('now'),            datetime('now'),           date('now','+3 days'), '14:00:00', 'General check-up',                 'Pending',   '', 5, 1),
(13, datetime('now','-4 days'),  datetime('now','-3 days'), date('now','-3 days'), '13:00:00', 'Back pain',                        'Rejected',  'Doctor is on leave that day. Please book another date.', 4, 6),
(14, datetime('now','-7 days'),  datetime('now','-6 days'), date('now','-6 days'), '17:00:00', 'Wrist injury after a fall',       'Completed', '', 4, 8),
(15, datetime('now','-4 days'),  datetime('now','-3 days'), date('now','-2 days'), '12:00:00', 'Blood pressure check',            'Cancelled', 'Cancelled at the patient''s request.', 1, 7);


INSERT INTO hospital_admission (id, created_at, updated_at, admission_date, discharge_date, reason, diagnosis, status, notes, doctor_id, nurse_id, patient_id, room_id) VALUES
(1, datetime('now','-3 days'),  datetime('now','-3 days'),  datetime('now','-3 days'),  NULL,                       'Irregular heartbeat',        'Atrial fibrillation',        'Admitted',   'Under observation, heart monitor attached', 1, 1, 3, 1),
(2, datetime('now','-1 days'),  datetime('now','-1 days'),  datetime('now','-1 days'),  NULL,                       'Repeated seizures',          'Epilepsy - uncontrolled',    'Admitted',   'ICU bed, check every 2 hours',              2, 2, 6, 7),
(3, datetime('now','-5 days'),  datetime('now','-5 days'),  datetime('now','-5 days'),  NULL,                       'Fractured wrist',            'Distal radius fracture',     'Admitted',   'Surgery done, plaster applied',             4, 3, 8, 3),
(4, datetime('now','-12 days'), datetime('now','-8 days'),  datetime('now','-12 days'), datetime('now','-8 days'),  'Severe asthma attack',       'Acute asthma',               'Discharged', 'Recovered well',                            3, 4, 5, 4),
(5, datetime('now','-20 days'), datetime('now','-15 days'), datetime('now','-20 days'), datetime('now','-15 days'), 'Severe abdominal pain',      'Gallstones - treated',       'Discharged', 'Discharged after 5 days',                   5, 1, 10, 2);


INSERT INTO hospital_medicine (id, created_at, updated_at, name, generic_name, category, manufacturer, description, price, quantity, low_stock_threshold, expiry_date, is_active) VALUES
(1,  datetime('now'), datetime('now'), 'Panadol 500mg Tablets',        'Paracetamol',                 'Painkiller',        '', 'Pain and fever',                85, 240, 50, date('now','+420 days'), 1),
(2,  datetime('now'), datetime('now'), 'Augmentin 625mg Tablets',      'Amoxicillin + Clavulanic acid','Antibiotic',        '', 'Bacterial infections',      780,  90, 20, date('now','+300 days'), 1),
(3,  datetime('now'), datetime('now'), 'Brufen 400mg Tablets',         'Ibuprofen',                   'Anti-inflammatory', '', 'Pain and swelling',         140, 120, 30, date('now','+365 days'), 1),
(4,  datetime('now'), datetime('now'), 'Risek 20mg Capsules',          'Omeprazole',                  'Antacid',           '', 'Acidity and stomach ulcers',290, 150, 30, date('now','+500 days'), 1),
(5,  datetime('now'), datetime('now'), 'Ventolin Inhaler',             'Salbutamol',                  'Respiratory',       '', 'Asthma relief',             520,  35, 10, date('now','+250 days'), 1),
(6,  datetime('now'), datetime('now'), 'Disprin 300mg Tablets',        'Aspirin',                     'Blood thinner',     '', 'Heart protection, pain',     45, 300, 50, date('now','+600 days'), 1),
(7,  datetime('now'), datetime('now'), 'Calpol Suspension 120mg/5ml',  'Paracetamol',                 'Pediatric',         '', 'Fever syrup for children',  190,   8, 15, date('now','+200 days'), 1),
(8,  datetime('now'), datetime('now'), 'Flagyl 400mg Tablets',         'Metronidazole',               'Antibiotic',        '', 'Stomach and gum infections',160,  75, 20, date('now','+330 days'), 1),
(9,  datetime('now'), datetime('now'), 'Concor 5mg Tablets',           'Bisoprolol',                  'Cardiac',           '', 'Blood pressure, heart rate',410,  60, 15, date('now','+400 days'), 1),
(10, datetime('now'), datetime('now'), 'Tegral 200mg Tablets',         'Carbamazepine',               'Neurology',         '', 'Epilepsy and nerve pain',   330,  45, 10, date('now','+380 days'), 1),
(11, datetime('now'), datetime('now'), 'Surbex Z Tablets',             'Multivitamin + Zinc',         'Vitamin',           '', 'Vitamin supplement',        350, 110, 25, date('now','+25 days'),  1),
(12, datetime('now'), datetime('now'), 'ORS Sachets',                  'Oral rehydration salts',      'Rehydration',       '', 'Dehydration',                35, 400, 80, date('now','+450 days'), 1),
(13, datetime('now'), datetime('now'), 'Diclofenac 50mg Tablets',      'Diclofenac sodium',           'Painkiller',        '', 'Joint and muscle pain',     120,   5, 15, date('now','+280 days'), 1);


INSERT INTO hospital_prescription (id, created_at, updated_at, diagnosis, notes, appointment_id, doctor_id, patient_id) VALUES
(1, datetime('now','-9 days'), datetime('now','-9 days'), 'Hypertension with mild angina',        'Reduce salt, walk 30 minutes daily', 1, 1, 1),
(2, datetime('now','-7 days'), datetime('now','-7 days'), 'Migraine',                             'Rest in a dark room during attacks', 2, 2, 2),
(3, datetime('now','-4 days'), datetime('now','-4 days'), 'Atrial fibrillation (observation)',    'Admit for monitoring',               3, 1, 3),
(4, datetime('now','-4 days'), datetime('now','-4 days'), 'Viral fever with cough',               'Plenty of fluids',                   4, 3, 4),
(5, datetime('now','-2 days'), datetime('now','-2 days'), 'Epilepsy - seizure follow-up',         'Never skip a dose',                  6, 2, 6),
(6, datetime('now','-1 days'), datetime('now','-1 days'), 'Seasonal influenza',                   'Rest for 3 days',                    7, 5, 7),
(7, datetime('now','-6 days'), datetime('now','-6 days'), 'Wrist fracture',                       'Keep the plaster dry',              14, 4, 8);

INSERT INTO hospital_prescriptionitem (id, dosage, frequency, duration_days, quantity, instructions, medicine_id, prescription_id) VALUES
(1,  '5mg',        'Once daily',                30, 30, 'Take in the morning',            9, 1),
(2,  '300mg',      'Once daily',                30, 30, 'After breakfast',                6, 1),
(3,  '500mg',      'Every 8 hours if needed',    5, 15, 'Do not exceed 3 tablets a day',  1, 2),
(4,  '20mg',       'Once daily',                 7,  7, 'Before breakfast',               4, 2),
(5,  '5mg',        'Once daily',                30, 30, 'Take in the morning',            9, 3),
(6,  '300mg',      'Once daily',                30, 30, 'After breakfast',                6, 3),
(7,  '5ml',        'Every 6 hours',              5,  1, 'Give after food',                7, 4),
(8,  '1 sachet',   'Twice daily',                3,  6, 'Mix in 200ml clean water',      12, 4),
(9,  '200mg',      'Twice daily',               30, 60, 'Take with food',                10, 5),
(10, '500mg',      'Three times a day',          3,  9, 'After meals',                    1, 6),
(11, '1 tablet',   'Once daily',                10, 10, 'After lunch',                   11, 6),
(12, '400mg',      'Three times a day',          7, 21, 'After meals',                    3, 7),
(13, '20mg',       'Once daily',                 7,  7, 'Before breakfast',               4, 7);


INSERT INTO hospital_bill (id, created_at, updated_at, bill_number, description, subtotal, discount, tax, total_amount, paid_amount, status, due_date, admission_id, appointment_id, patient_id) VALUES
(1, datetime('now','-9 days'),  datetime('now','-9 days'),  'BILL-00001', 'Cardiology consultation and ECG', 5500,   0, 0,   5500,   5500, 'Paid',    date('now','-9 days'), NULL, 1,    1),
(2, datetime('now','-7 days'),  datetime('now','-7 days'),  'BILL-00002', 'Neurology consultation and EEG',  11500,  0, 0,  11500,   5000, 'Partial', date('now','+3 days'), NULL, 2,    2),
(3, datetime('now','-4 days'),  datetime('now'),            'BILL-00003', 'Pediatric consultation',          2000,   0, 0,   2000,   2000, 'Paid',    date('now','-4 days'), NULL, 4,    4),
(4, datetime('now','-3 days'),  datetime('now'),            'BILL-00004', 'Admission - room 101 (3 days)',   64000,  4000, 0, 60000, 30000, 'Partial', date('now','+7 days'), 1,    NULL, 3),
(5, datetime('now','-8 days'),  datetime('now','-8 days'),  'BILL-00005', 'Admission - room 201 (4 days)',   22500,  0, 0,  22500,  22500, 'Paid',    date('now','-8 days'), 4,    NULL, 5),
(6, datetime('now','-15 days'), datetime('now','-15 days'), 'BILL-00006', 'Admission - room 102 (5 days)',   157400, 7400, 0,150000,150000, 'Paid',    date('now','-15 days'),5,    NULL, 10),
(7, datetime('now','-1 days'),  datetime('now','-1 days'),  'BILL-00007', 'General physician consultation',  1500,   0, 0,   1500,      0, 'Unpaid',  date('now','+5 days'), NULL, 7,    7),
(8, datetime('now','-2 days'),  datetime('now','-2 days'),  'BILL-00008', 'Admission - room 103 and surgery',150000, 0, 0, 150000,  50000, 'Partial', date('now','+10 days'),3,    NULL, 8);

INSERT INTO hospital_billitem (id, description, quantity, unit_price, bill_id) VALUES
(1,  'Consultation fee',                1,  3000, 1),
(2,  'ECG test',                        1,  2500, 1),
(3,  'Consultation fee',                1,  3500, 2),
(4,  'EEG test',                        1,  8000, 2),
(5,  'Consultation fee',                1,  2000, 3),
(6,  'Private room per day',            3, 12000, 4),
(7,  'Medicines and injections',        1, 18500, 4),
(8,  'Cardiac monitoring',              1,  9500, 4),
(9,  'General ward bed per day',        4,  3000, 5),
(10, 'Doctor visits',                   2,  2000, 5),
(11, 'Medicines',                       1,  6500, 5),
(12, 'Private room per day',            5, 12000, 6),
(13, 'Procedures and tests',             1, 85000, 6),
(14, 'Medicines and injections',        1, 12400, 6),
(15, 'Consultation fee',                1,  1500, 7),
(16, 'Semi-private room per day',       5,  6000, 8),
(17, 'Surgery and operation theatre',   1,120000, 8);


INSERT INTO hospital_payment (id, created_at, updated_at, amount, method, payment_date, reference, notes, bill_id, received_by_id, cashier_id) VALUES
(1, datetime('now','-9 days'),  datetime('now','-9 days'),    5500, 'Cash',          date('now','-9 days'),  'RCPT-1001', '',                        1, 1, 5),
(2, datetime('now','-7 days'),  datetime('now','-7 days'),    5000, 'Card',          date('now','-7 days'),  'RCPT-1002', 'Balance to be paid later', 2, 1, 5),
(3, datetime('now'),            datetime('now'),              2000, 'Mobile Wallet', date('now'),            'RCPT-1003', 'Easypaisa',               3, 1, 6),
(4, datetime('now'),            datetime('now'),             30000, 'Bank Transfer', date('now'),            'RCPT-1004', 'First installment',       4, 1, 6),
(5, datetime('now','-8 days'),  datetime('now','-8 days'),   22500, 'Cash',          date('now','-8 days'),  'RCPT-1005', '',                        5, 1, 5),
(6, datetime('now','-15 days'), datetime('now','-15 days'), 100000, 'Insurance',     date('now','-15 days'), 'RCPT-1006', 'Insurance claim',         6, 1, 6),
(7, datetime('now','-15 days'), datetime('now','-15 days'),  50000, 'Cash',          date('now','-15 days'), 'RCPT-1007', 'Remaining amount',        6, 1, 5),
(8, datetime('now','-2 days'),  datetime('now','-2 days'),   50000, 'Cash',          date('now','-2 days'),  'RCPT-1008', 'Advance for surgery',     8, 1, 6);


INSERT INTO hospital_activitylog (id, action, entity, entity_id, description, created_at, user_id) VALUES
(1, 'Created', 'Patient',     12, 'Patient "PAT-00012 - Imtiaz Ahmed" created',          datetime('now','-1 days'), 1),
(2, 'Created', 'Appointment', 10, 'Appointment booked for Imtiaz Ahmed with Dr. Farah Siddiqui', datetime('now','-4 hours'), 1),
(3, 'Created', 'Admission',    2, 'Usman Sheikh admitted to room 301',                   datetime('now','-1 days'), 1),
(4, 'Created', 'Payment',      4, 'Payment of Rs 30,000 recorded for BILL-00004',        datetime('now','-2 hours'), 1),
(5, 'Created', 'Payment',      3, 'Payment of Rs 2,000 recorded for BILL-00003',         datetime('now','-1 hours'), 1);



