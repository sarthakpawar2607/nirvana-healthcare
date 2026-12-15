import sqlite3
from datetime import datetime

DB_PATH = "nirvana.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS Patient (
            patient_id TEXT PRIMARY KEY,
            display_name TEXT NOT NULL,
            age_group TEXT DEFAULT 'Unknown',
            blood_group TEXT DEFAULT 'Unknown',
            bio TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS MedicalHistory (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            event_date TEXT DEFAULT 'Unknown',
            status TEXT DEFAULT 'Verified by User',
            FOREIGN KEY (patient_id) REFERENCES Patient(patient_id)
        );

        CREATE TABLE IF NOT EXISTS Prescription (
            prescription_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            record_date TEXT DEFAULT 'Unknown',
            medicine_name TEXT NOT NULL,
            details TEXT NOT NULL,
            FOREIGN KEY (patient_id) REFERENCES Patient(patient_id)
        );

        CREATE TABLE IF NOT EXISTS Report (
            report_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            report_type TEXT NOT NULL,
            report_date TEXT DEFAULT 'Unknown',
            notes TEXT NOT NULL,
            FOREIGN KEY (patient_id) REFERENCES Patient(patient_id)
        );

        CREATE TABLE IF NOT EXISTS Allergy (
            allergy_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            substance TEXT NOT NULL,
            reaction TEXT NOT NULL,
            recorded_date TEXT DEFAULT 'Unknown',
            status TEXT DEFAULT 'Needs Confirmation',
            notes TEXT DEFAULT '',
            FOREIGN KEY (patient_id) REFERENCES Patient(patient_id)
        );

        CREATE TABLE IF NOT EXISTS SymptomLog (
            symptom_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            symptom_text TEXT NOT NULL,
            start_date TEXT DEFAULT 'Unknown',
            duration TEXT DEFAULT 'Unknown',
            severity TEXT DEFAULT 'Mild',
            notes TEXT DEFAULT '',
            FOREIGN KEY (patient_id) REFERENCES Patient(patient_id)
        );

        CREATE TABLE IF NOT EXISTS SuggestionLog (
            suggestion_id INTEGER PRIMARY KEY AUTOINCREMENT,
            symptom_id INTEGER NOT NULL,
            summary_text TEXT NOT NULL,
            disclaimer TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (symptom_id) REFERENCES SymptomLog(symptom_id)
        );
        """
    )
    conn.commit()
    seed_synthetic_data(conn)
    conn.close()


def seed_synthetic_data(conn):
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM Patient")
    if cur.fetchone()[0] > 0:
        return

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur.execute(
        """
        INSERT INTO Patient (patient_id, display_name, age_group, blood_group, bio, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            "PAT-SYN-001",
            "Maya Lin (Synthetic)",
            "Adult (26-40)",
            "O+",
            "Fictional outpatient record set demonstrating allergy tracking, lab metadata, and prescription notes.",
            now,
        ),
    )

    # Appendix B Synthetic Sample Records (SYN-001 to SYN-004)
    cur.executemany(
        """
        INSERT INTO MedicalHistory (patient_id, category, title, description, event_date, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "PAT-SYN-001",
                "Condition",
                "Seasonal Allergic Rhinitis (SYN-001)",
                "Recurring spring sneezing, itchy eyes, and nasal congestion noted during high pollen weeks.",
                "2025-04-10",
                "Verified by User",
            ),
            (
                "PAT-SYN-001",
                "Report",
                "Routine CBC & Vitamin Panel Metadata (SYN-002)",
                "Lab report metadata logged from outpatient visit; borderline low vitamin D noted for physician review.",
                "2025-05-02",
                "Verified by User",
            ),
            (
                "PAT-SYN-001",
                "Prescription",
                "Cetirizine 10mg Note (SYN-003)",
                "User-entered prescription note for seasonal sneezing relief. System does not recommend dosages.",
                "2025-05-03",
                "Verified by User",
            ),
            (
                "PAT-SYN-001",
                "Allergy",
                "Penicillin Sensitivity (SYN-004)",
                "Possible mild skin rash reported years ago; substance and reaction require clinician confirmation.",
                "Unknown",
                "Needs Confirmation",
            ),
        ],
    )

    cur.execute(
        """
        INSERT INTO Allergy (patient_id, substance, reaction, recorded_date, status, notes)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            "PAT-SYN-001",
            "Penicillin (Synthetic)",
            "Mild skin rash reported",
            "Unknown",
            "Needs Confirmation",
            "Requires clinician confirmation before medication changes.",
        ),
    )

    cur.execute(
        """
        INSERT INTO Prescription (patient_id, record_date, medicine_name, details)
        VALUES (?, ?, ?, ?)
        """,
        (
            "PAT-SYN-001",
            "2025-05-03",
            "Cetirizine 10mg (User-Logged Note)",
            "Recorded as written on outpatient prescription for seasonal allergy symptoms.",
        ),
    )

    cur.execute(
        """
        INSERT INTO Report (patient_id, report_type, report_date, notes)
        VALUES (?, ?, ?, ?)
        """,
        (
            "PAT-SYN-001",
            "Complete Blood Count & Vitamin Panel",
            "2025-05-02",
            "Outpatient lab metadata entry; follow-up discussed during checkup.",
        ),
    )

    conn.commit()