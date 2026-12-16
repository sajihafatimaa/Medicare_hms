












CREATE TABLE "hospital_department" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "name" varchar(100) NOT NULL UNIQUE,
    "description" text NOT NULL,
    "location" varchar(150) NOT NULL,
    "phone" varchar(20) NOT NULL,
    "is_active" bool NOT NULL
);





CREATE TABLE "hospital_patient" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "code" varchar(20) NOT NULL UNIQUE,
    "first_name" varchar(100) NOT NULL,
    "last_name" varchar(100) NOT NULL,
    "gender" varchar(10) NOT NULL,
    "date_of_birth" date NULL,
    "phone" varchar(20) NOT NULL,
    "email" varchar(254) NOT NULL,
    "address" text NOT NULL,
    "blood_group" varchar(3) NOT NULL,
    "emergency_contact_name" varchar(100) NOT NULL,
    "emergency_contact_phone" varchar(20) NOT NULL,
    "allergies" text NOT NULL,
    "medical_history" text NOT NULL,
    "user_id" integer NULL UNIQUE REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED
);





CREATE TABLE "hospital_doctor" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "gender" varchar(10) NOT NULL,
    "phone" varchar(20) NOT NULL,
    "specialization" varchar(100) NOT NULL,
    "qualification" varchar(200) NOT NULL,
    "experience_years" integer unsigned NOT NULL CHECK ("experience_years" >= 0),
    "consultation_fee" decimal NOT NULL,
    "available_days" varchar(100) NOT NULL,
    "department_id" bigint NULL REFERENCES "hospital_department" ("id") DEFERRABLE INITIALLY DEFERRED,
    "user_id" integer NOT NULL UNIQUE REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED,
    "salary" decimal NOT NULL DEFAULT 0
);
CREATE INDEX "hospital_doctor_department_id_d5506b9f" ON "hospital_doctor" ("department_id");





CREATE TABLE "hospital_nurse" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "first_name" varchar(100) NOT NULL,
    "last_name" varchar(100) NOT NULL,
    "gender" varchar(10) NOT NULL,
    "phone" varchar(20) NOT NULL,
    "email" varchar(254) NOT NULL,
    "address" text NOT NULL,
    "shift" varchar(10) NOT NULL,
    "salary" decimal NOT NULL,
    "joining_date" date NULL,
    "is_active" bool NOT NULL,
    "department_id" bigint NULL REFERENCES "hospital_department" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_nurse_department_id_49d081f6" ON "hospital_nurse" ("department_id");





CREATE TABLE "hospital_staff" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "first_name" varchar(100) NOT NULL,
    "last_name" varchar(100) NOT NULL,
    "gender" varchar(10) NOT NULL,
    "phone" varchar(20) NOT NULL,
    "email" varchar(254) NOT NULL,
    "address" text NOT NULL,
    "role" varchar(20) NOT NULL,
    "salary" decimal NOT NULL,
    "joining_date" date NULL,
    "is_active" bool NOT NULL,
    "department_id" bigint NULL REFERENCES "hospital_department" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_staff_department_id_6d81976f" ON "hospital_staff" ("department_id");





CREATE TABLE "hospital_room" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "room_number" varchar(20) NOT NULL UNIQUE,
    "room_type" varchar(20) NOT NULL,
    "floor" integer NOT NULL,
    "capacity" integer unsigned NOT NULL CHECK ("capacity" >= 0),
    "price_per_day" decimal NOT NULL,
    "status" varchar(15) NOT NULL,
    "description" text NOT NULL,
    "department_id" bigint NULL REFERENCES "hospital_department" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_room_department_id_c091305e" ON "hospital_room" ("department_id");





CREATE TABLE "hospital_appointment" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "appointment_date" date NOT NULL,
    "appointment_time" time NOT NULL,
    "reason" text NOT NULL,
    "status" varchar(10) NOT NULL,
    "admin_remarks" text NOT NULL,
    "doctor_id" bigint NOT NULL REFERENCES "hospital_doctor" ("id") DEFERRABLE INITIALLY DEFERRED,
    "patient_id" bigint NOT NULL REFERENCES "hospital_patient" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_appointment_doctor_id_45ff691b" ON "hospital_appointment" ("doctor_id");
CREATE INDEX "hospital_appointment_patient_id_a5ddf974" ON "hospital_appointment" ("patient_id");





CREATE TABLE "hospital_admission" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "admission_date" datetime NOT NULL,
    "discharge_date" datetime NULL,
    "reason" text NOT NULL,
    "diagnosis" text NOT NULL,
    "status" varchar(10) NOT NULL,
    "notes" text NOT NULL,
    "doctor_id" bigint NULL REFERENCES "hospital_doctor" ("id") DEFERRABLE INITIALLY DEFERRED,
    "patient_id" bigint NOT NULL REFERENCES "hospital_patient" ("id") DEFERRABLE INITIALLY DEFERRED,
    "room_id" bigint NOT NULL REFERENCES "hospital_room" ("id") DEFERRABLE INITIALLY DEFERRED,
    "nurse_id" bigint NULL REFERENCES "hospital_nurse" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_admission_doctor_id_5046cbb4" ON "hospital_admission" ("doctor_id");
CREATE INDEX "hospital_admission_patient_id_9154e48a" ON "hospital_admission" ("patient_id");
CREATE INDEX "hospital_admission_room_id_8db5ce8c" ON "hospital_admission" ("room_id");
CREATE INDEX "hospital_admission_nurse_id_a1c2d3e4" ON "hospital_admission" ("nurse_id");





CREATE TABLE "hospital_medicine" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "name" varchar(150) NOT NULL,
    "generic_name" varchar(150) NOT NULL,
    "category" varchar(100) NOT NULL,
    "manufacturer" varchar(150) NOT NULL,
    "description" text NOT NULL,
    "price" decimal NOT NULL,
    "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0),
    "low_stock_threshold" integer unsigned NOT NULL CHECK ("low_stock_threshold" >= 0),
    "expiry_date" date NULL,
    "is_active" bool NOT NULL
);





CREATE TABLE "hospital_prescription" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "diagnosis" text NOT NULL,
    "notes" text NOT NULL,
    "appointment_id" bigint NULL REFERENCES "hospital_appointment" ("id") DEFERRABLE INITIALLY DEFERRED,
    "doctor_id" bigint NOT NULL REFERENCES "hospital_doctor" ("id") DEFERRABLE INITIALLY DEFERRED,
    "patient_id" bigint NOT NULL REFERENCES "hospital_patient" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_prescription_appointment_id_d2da8fb8" ON "hospital_prescription" ("appointment_id");
CREATE INDEX "hospital_prescription_doctor_id_03b75778" ON "hospital_prescription" ("doctor_id");
CREATE INDEX "hospital_prescription_patient_id_5eef2b24" ON "hospital_prescription" ("patient_id");





CREATE TABLE "hospital_prescriptionitem" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "dosage" varchar(100) NOT NULL,
    "frequency" varchar(100) NOT NULL,
    "duration_days" integer unsigned NOT NULL CHECK ("duration_days" >= 0),
    "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0),
    "instructions" varchar(255) NOT NULL,
    "medicine_id" bigint NOT NULL REFERENCES "hospital_medicine" ("id") DEFERRABLE INITIALLY DEFERRED,
    "prescription_id" bigint NOT NULL REFERENCES "hospital_prescription" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_prescriptionitem_medicine_id_e5674ec9" ON "hospital_prescriptionitem" ("medicine_id");
CREATE INDEX "hospital_prescriptionitem_prescription_id_ac960c84" ON "hospital_prescriptionitem" ("prescription_id");





CREATE TABLE "hospital_bill" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "bill_number" varchar(20) NOT NULL UNIQUE,
    "description" varchar(255) NOT NULL,
    "subtotal" decimal NOT NULL,
    "discount" decimal NOT NULL,
    "tax" decimal NOT NULL,
    "total_amount" decimal NOT NULL,
    "paid_amount" decimal NOT NULL,
    "status" varchar(10) NOT NULL,
    "due_date" date NULL,
    "admission_id" bigint NULL REFERENCES "hospital_admission" ("id") DEFERRABLE INITIALLY DEFERRED,
    "appointment_id" bigint NULL REFERENCES "hospital_appointment" ("id") DEFERRABLE INITIALLY DEFERRED,
    "patient_id" bigint NOT NULL REFERENCES "hospital_patient" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_bill_admission_id_22950452" ON "hospital_bill" ("admission_id");
CREATE INDEX "hospital_bill_appointment_id_fe300e3f" ON "hospital_bill" ("appointment_id");
CREATE INDEX "hospital_bill_patient_id_8d2ab815" ON "hospital_bill" ("patient_id");





CREATE TABLE "hospital_billitem" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "description" varchar(255) NOT NULL,
    "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0),
    "unit_price" decimal NOT NULL,
    "bill_id" bigint NOT NULL REFERENCES "hospital_bill" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_billitem_bill_id_0c9570ab" ON "hospital_billitem" ("bill_id");





CREATE TABLE "hospital_payment" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "amount" decimal NOT NULL,
    "method" varchar(15) NOT NULL,
    "payment_date" date NOT NULL,
    "reference" varchar(100) NOT NULL,
    "notes" varchar(255) NOT NULL,
    "bill_id" bigint NOT NULL REFERENCES "hospital_bill" ("id") DEFERRABLE INITIALLY DEFERRED,
    "received_by_id" integer NULL REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED,
    "cashier_id" bigint NULL REFERENCES "hospital_staff" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_payment_bill_id_17bbe54e" ON "hospital_payment" ("bill_id");
CREATE INDEX "hospital_payment_received_by_id_ad8cda32" ON "hospital_payment" ("received_by_id");
CREATE INDEX "hospital_payment_cashier_id_b5f6a7c8" ON "hospital_payment" ("cashier_id");





CREATE TABLE "hospital_activitylog" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "action" varchar(30) NOT NULL,
    "entity" varchar(50) NOT NULL,
    "entity_id" integer unsigned NULL CHECK ("entity_id" >= 0),
    "description" varchar(255) NOT NULL,
    "created_at" datetime NOT NULL,
    "user_id" integer NULL REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX "hospital_activitylog_user_id_d2e73822" ON "hospital_activitylog" ("user_id");





CREATE TABLE "accounts_adminprofile" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "phone" varchar(20) NOT NULL,
    "user_id" integer NOT NULL UNIQUE REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED
);




CREATE TABLE "hospital_contactmessage" (
    "id" integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    "created_at" datetime NOT NULL,
    "updated_at" datetime NOT NULL,
    "name" varchar(150) NOT NULL,
    "email" varchar(254) NOT NULL,
    "phone" varchar(20) NOT NULL,
    "subject" varchar(200) NOT NULL,
    "message" text NOT NULL,
    "is_resolved" bool NOT NULL
);
