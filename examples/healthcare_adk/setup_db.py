"""Seeds the PostgreSQL database with sample healthcare data.

Run this once before running the agent:
    python setup_db.py
"""

import psycopg2

CONN = "postgresql://postgres:dev@localhost:5432/genaiops"


def setup():
    conn = psycopg2.connect(CONN)
    conn.autocommit = True
    cur = conn.cursor()

    # --- Patients ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            patient_id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            dob DATE NOT NULL,
            gender TEXT,
            insurance_provider TEXT,
            insurance_id TEXT,
            allergies TEXT[],
            current_medications TEXT[],
            conditions TEXT[]
        )
    """)

    # --- Lab Results ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS lab_results (
            result_id SERIAL PRIMARY KEY,
            patient_id INTEGER REFERENCES patients(patient_id),
            test_name TEXT NOT NULL,
            value NUMERIC,
            unit TEXT,
            reference_range TEXT,
            status TEXT,
            collected_at TIMESTAMP DEFAULT NOW()
        )
    """)

    # --- Appointments ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            appointment_id SERIAL PRIMARY KEY,
            patient_id INTEGER REFERENCES patients(patient_id),
            provider_name TEXT NOT NULL,
            department TEXT,
            scheduled_at TIMESTAMP NOT NULL,
            status TEXT DEFAULT 'scheduled',
            notes TEXT
        )
    """)

    # --- Seed data ---
    cur.execute("SELECT COUNT(*) FROM patients")
    if cur.fetchone()[0] == 0:
        cur.execute("""
            INSERT INTO patients (name, dob, gender, insurance_provider, insurance_id, allergies, current_medications, conditions)
            VALUES
            ('Sarah Johnson', '1985-03-15', 'F', 'BlueCross', 'BC-2024-8891',
             ARRAY['penicillin', 'sulfa drugs'],
             ARRAY['metformin 500mg', 'lisinopril 10mg', 'atorvastatin 20mg'],
             ARRAY['type 2 diabetes', 'hypertension', 'hyperlipidemia']),

            ('Michael Chen', '1972-11-02', 'M', 'Aetna', 'AET-2024-3345',
             ARRAY['latex'],
             ARRAY['omeprazole 20mg', 'sertraline 50mg'],
             ARRAY['GERD', 'major depressive disorder']),

            ('Emily Rodriguez', '1990-07-22', 'F', 'UnitedHealth', 'UH-2024-7720',
             ARRAY[]::TEXT[],
             ARRAY['levothyroxine 75mcg', 'vitamin D 2000IU'],
             ARRAY['hypothyroidism']),

            ('James Williams', '1958-01-30', 'M', 'Medicare', 'MC-2024-5567',
             ARRAY['aspirin', 'codeine'],
             ARRAY['amlodipine 5mg', 'metoprolol 50mg', 'warfarin 5mg', 'furosemide 40mg'],
             ARRAY['atrial fibrillation', 'heart failure', 'hypertension', 'chronic kidney disease stage 3'])
        """)

        cur.execute("""
            INSERT INTO lab_results (patient_id, test_name, value, unit, reference_range, status, collected_at)
            VALUES
            (1, 'HbA1c', 7.2, '%', '4.0-5.6', 'high', '2026-05-20'),
            (1, 'Fasting Glucose', 145, 'mg/dL', '70-100', 'high', '2026-05-20'),
            (1, 'Total Cholesterol', 210, 'mg/dL', '<200', 'high', '2026-05-20'),
            (1, 'LDL', 130, 'mg/dL', '<100', 'high', '2026-05-20'),
            (1, 'Creatinine', 0.9, 'mg/dL', '0.6-1.2', 'normal', '2026-05-20'),
            (1, 'Blood Pressure', 142, 'mmHg systolic', '<130', 'high', '2026-05-20'),

            (4, 'INR', 2.8, '', '2.0-3.0', 'normal', '2026-05-18'),
            (4, 'BNP', 450, 'pg/mL', '<100', 'high', '2026-05-18'),
            (4, 'Creatinine', 1.8, 'mg/dL', '0.6-1.2', 'high', '2026-05-18'),
            (4, 'eGFR', 38, 'mL/min', '>60', 'low', '2026-05-18'),
            (4, 'Potassium', 5.1, 'mEq/L', '3.5-5.0', 'high', '2026-05-18'),
            (4, 'Hemoglobin', 11.2, 'g/dL', '13.5-17.5', 'low', '2026-05-18')
        """)

        cur.execute("""
            INSERT INTO appointments (patient_id, provider_name, department, scheduled_at, status, notes)
            VALUES
            (1, 'Dr. Patel', 'Endocrinology', '2026-06-01 09:00', 'scheduled', 'Follow-up for diabetes management'),
            (1, 'Dr. Kim', 'Cardiology', '2026-06-15 14:00', 'scheduled', 'Annual cardiac screening'),
            (4, 'Dr. Martinez', 'Cardiology', '2026-05-28 10:30', 'scheduled', 'Heart failure follow-up'),
            (4, 'Dr. Lee', 'Nephrology', '2026-06-05 11:00', 'scheduled', 'CKD monitoring')
        """)

        print("Seeded 4 patients, 12 lab results, 4 appointments.")
    else:
        print("Data already exists, skipping seed.")

    cur.close()
    conn.close()


if __name__ == "__main__":
    setup()
