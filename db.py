from __future__ import annotations

import sqlite3
from pathlib import Path


APP_NAME = "XTechCRM"


# Resolve and create the local app data directory.
def get_app_data_dir() -> Path:
    base = Path.home() / "AppData" / "Local" / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


# Build the full path to the SQLite database file.
def get_db_path() -> Path:
    return get_app_data_dir() / "crm.db"


# Open a SQLite connection with foreign keys enabled.
def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# Create all required tables if they don't exist yet.
def init_db() -> None:
    schema = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone TEXT NOT NULL UNIQUE,
        name TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        last_active TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS industries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        industry_id INTEGER,
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT,
        status TEXT DEFAULT 'active',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (industry_id) REFERENCES industries(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS custom_fields (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        industry_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        field_type TEXT NOT NULL,
        FOREIGN KEY (industry_id) REFERENCES industries(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS customer_custom_fields (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        custom_field_id INTEGER NOT NULL,
        value TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
        FOREIGN KEY (custom_field_id) REFERENCES custom_fields(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        file_name TEXT NOT NULL,
        file_path TEXT NOT NULL,
        file_type TEXT NOT NULL,
        uploaded_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        title TEXT NOT NULL,
        due_at TEXT,
        status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS activity_timeline (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        activity_type TEXT NOT NULL,
        details TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS lead_scores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL UNIQUE,
        score INTEGER NOT NULL,
        reason TEXT,
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS followups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        next_action TEXT NOT NULL,
        due_at TEXT,
        status TEXT DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS behavior_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        event_type TEXT NOT NULL,
        metadata TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        generated_at TEXT NOT NULL DEFAULT (datetime('now')),
        file_path TEXT
    );

    CREATE TABLE IF NOT EXISTS voice_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        file_path TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
    );

    """

    with get_connection() as conn:
        conn.executescript(schema)
    seed_industries()


# Normalize phone input for consistent lookup.
def normalize_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if phone.strip().startswith("+"):
        return f"+{digits}"
    return digits


# Fetch a user row by phone number.
def get_user_by_phone(phone: str) -> tuple[int, str, str | None] | None:
    normalized = normalize_phone(phone)
    candidates = {normalized}
    if normalized.startswith("+"):
        candidates.add(normalized.lstrip("+"))
    else:
        candidates.add(f"+{normalized}")
    with get_connection() as conn:
        placeholders = ", ".join("?" for _ in candidates)
        row = conn.execute(
            f"SELECT id, phone, name FROM users WHERE phone IN ({placeholders})",
            tuple(candidates),
        ).fetchone()
    return row if row else None


# Insert a new user and return the new user id.
def create_user(phone: str, name: str | None) -> int:
    normalized = normalize_phone(phone)
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO users (phone, name) VALUES (?, ?)",
            (normalized, name),
        )
        return int(cursor.lastrowid)


# Update the user's name.
def update_user_name(user_id: int, name: str | None) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE users SET name = ? WHERE id = ?", (name, user_id))


# Create a login session for the user.
def create_session(user_id: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sessions (user_id, last_active) VALUES (?, datetime('now'))",
            (user_id,),
        )


# Seed default industries and their custom fields if missing.
def seed_industries() -> None:
    defaults = {
        "Real Estate": [
            "Unit Code",
            "Type",
            "Price",
            "Location",
            "Status",
            "Images",
        ],
        "Gym": [
            "Plan",
            "Start Date",
            "Expiry Date",
            "Attendance",
        ],
        "Clinic": [
            "Patient Name",
            "History",
            "Appointments",
            "Notes",
        ],
        "Decor": [
            "Project Name",
            "Materials",
            "Quotations",
            "Files",
        ],
        "Supermarket": [
            "Products",
            "Inventory",
            "Orders",
            "Suppliers",
        ],
    }

    with get_connection() as conn:
        for industry_name, fields in defaults.items():
            row = conn.execute(
                "SELECT id FROM industries WHERE name = ?",
                (industry_name,),
            ).fetchone()
            if row:
                industry_id = row[0]
            else:
                cursor = conn.execute(
                    "INSERT INTO industries (name) VALUES (?)",
                    (industry_name,),
                )
                industry_id = int(cursor.lastrowid)

            for field_name in fields:
                exists = conn.execute(
                    """
                    SELECT 1 FROM custom_fields
                    WHERE industry_id = ? AND name = ?
                    """,
                    (industry_id, field_name),
                ).fetchone()
                if not exists:
                    conn.execute(
                        """
                        INSERT INTO custom_fields (industry_id, name, field_type)
                        VALUES (?, ?, 'text')
                        """,
                        (industry_id, field_name),
                    )


# List all industries.
def list_industries() -> list[tuple[int, str]]:
    with get_connection() as conn:
        return conn.execute("SELECT id, name FROM industries ORDER BY name").fetchall()


# Create a new industry and return its id.
def create_industry(name: str) -> int:
    with get_connection() as conn:
        cursor = conn.execute("INSERT INTO industries (name) VALUES (?)", (name,))
        return int(cursor.lastrowid)


# List custom fields for an industry.
def list_custom_fields(industry_id: int) -> list[tuple[int, str, str]]:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, name, field_type
            FROM custom_fields
            WHERE industry_id = ?
            ORDER BY id
            """,
            (industry_id,),
        ).fetchall()


# Create a custom field for an industry.
def create_custom_field(industry_id: int, name: str, field_type: str = "text") -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO custom_fields (industry_id, name, field_type) VALUES (?, ?, ?)",
            (industry_id, name, field_type),
        )
        return int(cursor.lastrowid)


# List customers with their industry.
def list_customers() -> list[tuple[int, str, str | None, str | None, str | None, int | None]]:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT c.id, c.name, c.phone, c.email, c.status, c.industry_id
            FROM customers c
            ORDER BY c.name
            """
        ).fetchall()


# Get a single customer by ID.
def get_customer_by_id(
    customer_id: int,
) -> tuple[int, str, str | None, str | None, str | None, int | None] | None:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT c.id, c.name, c.phone, c.email, c.status, c.industry_id
            FROM customers c
            WHERE c.id = ?
            """,
            (customer_id,),
        ).fetchone()


# Get custom field values for a customer.
def get_customer_custom_field_values(customer_id: int) -> dict[int, str]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT custom_field_id, value
            FROM customer_custom_fields
            WHERE customer_id = ?
            """,
            (customer_id,),
        ).fetchall()
        return {row[0]: row[1] for row in rows}


# Create a customer with custom field values.
def create_customer(
    industry_id: int,
    name: str,
    phone: str | None,
    email: str | None,
    status: str,
    custom_values: dict[int, str],
) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO customers (industry_id, name, phone, email, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (industry_id, name, phone, email, status),
        )
        customer_id = int(cursor.lastrowid)
        for field_id, value in custom_values.items():
            conn.execute(
                """
                INSERT INTO customer_custom_fields (customer_id, custom_field_id, value)
                VALUES (?, ?, ?)
                """,
                (customer_id, field_id, value),
            )
        return customer_id


# Update a customer and custom field values.
def update_customer(
    customer_id: int,
    industry_id: int,
    name: str,
    phone: str | None,
    email: str | None,
    status: str,
    custom_values: dict[int, str],
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE customers
            SET industry_id = ?, name = ?, phone = ?, email = ?, status = ?
            WHERE id = ?
            """,
            (industry_id, name, phone, email, status, customer_id),
        )
        conn.execute(
            "DELETE FROM customer_custom_fields WHERE customer_id = ?",
            (customer_id,),
        )
        for field_id, value in custom_values.items():
            conn.execute(
                """
                INSERT INTO customer_custom_fields (customer_id, custom_field_id, value)
                VALUES (?, ?, ?)
                """,
                (customer_id, field_id, value),
            )


# Delete a customer and related custom values.
def delete_customer(customer_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM customers WHERE id = ?", (customer_id,))


# List uploaded files.
def list_files() -> list[tuple[int, str, str, str, str, int | None]]:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, file_name, file_path, file_type, uploaded_at, customer_id
            FROM files
            ORDER BY uploaded_at DESC
            """
        ).fetchall()


# Create a file record.
def create_file(
    customer_id: int | None,
    file_name: str,
    file_path: str,
    file_type: str,
) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO files (customer_id, file_name, file_path, file_type)
            VALUES (?, ?, ?, ?)
            """,
            (customer_id, file_name, file_path, file_type),
        )
        return int(cursor.lastrowid)


# Delete a file record.
def delete_file(file_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM files WHERE id = ?", (file_id,))


# List notifications/reminders.
def list_notifications() -> list[tuple[int, int | None, str, str | None, str, str]]:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, customer_id, title, due_at, status, created_at
            FROM notifications
            ORDER BY due_at IS NULL, due_at, created_at DESC
            """
        ).fetchall()


# Create a notification/reminder.
def create_notification(
    customer_id: int | None,
    title: str,
    due_at: str | None,
    status: str,
) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO notifications (customer_id, title, due_at, status)
            VALUES (?, ?, ?, ?)
            """,
            (customer_id, title, due_at, status),
        )
        return int(cursor.lastrowid)


# Update a notification/reminder.
def update_notification(
    notification_id: int,
    customer_id: int | None,
    title: str,
    due_at: str | None,
    status: str,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE notifications
            SET customer_id = ?, title = ?, due_at = ?, status = ?
            WHERE id = ?
            """,
            (customer_id, title, due_at, status, notification_id),
        )


# Delete a notification/reminder.
def delete_notification(notification_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM notifications WHERE id = ?", (notification_id,))


# Add an activity timeline entry.
def add_activity(customer_id: int | None, activity_type: str, details: str | None) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO activity_timeline (customer_id, activity_type, details)
            VALUES (?, ?, ?)
            """,
            (customer_id, activity_type, details),
        )


# List activity timeline entries for a customer.
def list_activity(customer_id: int) -> list[tuple[int, str, str | None, str]]:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, activity_type, details, created_at
            FROM activity_timeline
            WHERE customer_id = ?
            ORDER BY created_at DESC
            """,
            (customer_id,),
        ).fetchall()


# Track a behavior event for a customer.
def add_behavior_event(customer_id: int, event_type: str, metadata: str | None) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO behavior_events (customer_id, event_type, metadata)
            VALUES (?, ?, ?)
            """,
            (customer_id, event_type, metadata),
        )


# Count files for a customer.
def count_files_for_customer(customer_id: int) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM files WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()
        return int(row[0]) if row else 0


# Count activities for a customer.
def count_activities_for_customer(customer_id: int) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM activity_timeline WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()
        return int(row[0]) if row else 0


# Count notifications for a customer.
def count_notifications_for_customer(customer_id: int) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()
        return int(row[0]) if row else 0


# Count behavior events for a customer.
def count_behavior_for_customer(customer_id: int) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM behavior_events WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()
        return int(row[0]) if row else 0


# Upsert a lead score for a customer.
def upsert_lead_score(customer_id: int, score: int, reason: str | None) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO lead_scores (customer_id, score, reason, updated_at)
            VALUES (?, ?, ?, datetime('now'))
            ON CONFLICT(customer_id) DO UPDATE SET
                score = excluded.score,
                reason = excluded.reason,
                updated_at = datetime('now')
            """,
            (customer_id, score, reason),
        )


# Get a lead score for a customer.
def get_lead_score(customer_id: int) -> tuple[int, str | None] | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT score, reason FROM lead_scores WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()
        return row if row else None


# Create a follow-up task.
def create_followup(customer_id: int, next_action: str, due_at: str | None) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO followups (customer_id, next_action, due_at, status)
            VALUES (?, ?, ?, 'open')
            """,
            (customer_id, next_action, due_at),
        )
        return int(cursor.lastrowid)


# List follow-ups optionally filtered by status.
def list_followups(status: str | None = None) -> list[tuple[int, int, str, str | None, str, str]]:
    with get_connection() as conn:
        if status:
            return conn.execute(
                """
                SELECT id, customer_id, next_action, due_at, status, created_at
                FROM followups
                WHERE status = ?
                ORDER BY due_at IS NULL, due_at, created_at DESC
                """,
                (status,),
            ).fetchall()
        return conn.execute(
            """
            SELECT id, customer_id, next_action, due_at, status, created_at
            FROM followups
            ORDER BY due_at IS NULL, due_at, created_at DESC
            """
        ).fetchall()


# Check if an open follow-up exists for a customer.
def has_open_followup(customer_id: int) -> bool:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM followups WHERE customer_id = ? AND status = 'open' LIMIT 1",
            (customer_id,),
        ).fetchone()
        return row is not None


# Create a report entry.
def create_report(name: str, file_path: str) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO reports (name, file_path) VALUES (?, ?)",
            (name, file_path),
        )
        return int(cursor.lastrowid)


# List generated reports.
def list_reports() -> list[tuple[int, str, str, str | None]]:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, name, generated_at, file_path
            FROM reports
            ORDER BY generated_at DESC
            """
        ).fetchall()


