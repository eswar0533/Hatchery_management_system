# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Relational Database Layer with Role-Based Authentication (SQLite)
# Domain: Hanuman Sri Hatcharies / Coastal Andhra Pradesh

import sqlite3
import os
import json
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "hatchery.db")

def hash_password(password: str) -> str:
    """Computes SHA-256 hash for secure credential storage."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes all relational SQL tables with constraints and indexes."""
    with get_connection() as conn:
        cursor = conn.cursor()

        # 1. Users Table (Role-Based Access: 'admin' vs 'user')
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user', -- 'admin' or 'user'
                full_name TEXT NOT NULL,
                phone TEXT,
                district TEXT DEFAULT 'Konaseema',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. Seed Bookings Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS seed_bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id TEXT UNIQUE NOT NULL,
                username TEXT DEFAULT 'farmer',
                farmer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                district TEXT NOT NULL,
                species TEXT NOT NULL,
                pl_stage TEXT NOT NULL,
                quantity_lakhs REAL NOT NULL,
                delivery_date TEXT NOT NULL,
                pcr_status TEXT DEFAULT 'VERIFIED_NEGATIVE',
                estimated_price_inr REAL,
                status TEXT DEFAULT 'CONFIRMED', -- 'PENDING_PCR', 'CONFIRMED', 'PACKED', 'DISPATCHED', 'DELIVERED'
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 3. Water Quality Logs Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS water_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tank_id TEXT NOT NULL,
                temperature REAL NOT NULL,
                salinity REAL NOT NULL,
                ph REAL NOT NULL,
                dissolved_oxygen REAL NOT NULL,
                ammonia REAL NOT NULL,
                status TEXT NOT NULL,
                diagnosis TEXT,
                logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 4. Batch Production Calculator History Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS batch_production (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_code TEXT UNIQUE NOT NULL,
                tank_count INTEGER NOT NULL,
                tank_volume_liters REAL NOT NULL,
                stocking_density REAL NOT NULL,
                total_water_volume_liters REAL NOT NULL,
                initial_nauplii_stocked REAL NOT NULL,
                survival_rate_percent REAL NOT NULL,
                estimated_pl_production REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 5. Multi-Agent Conversation History Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT DEFAULT 'default_session',
                username TEXT DEFAULT 'guest',
                role TEXT NOT NULL,
                department TEXT,
                intent TEXT,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 6. Day 7 Human-in-the-Loop Approval Checkpoints Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS approval_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT UNIQUE NOT NULL,
                username TEXT DEFAULT 'farmer',
                source TEXT DEFAULT 'web_form',
                raw_message TEXT,
                summary_line TEXT NOT NULL,
                order_json TEXT NOT NULL,
                current_node TEXT DEFAULT 'owner_approval',
                status TEXT DEFAULT 'PENDING',
                owner_note TEXT DEFAULT '',
                decided_by TEXT DEFAULT '',
                booking_id TEXT DEFAULT '',
                reply TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                decided_at TIMESTAMP
            )
        """)

        # Ensure backwards-compatible column migrations for existing hatchery.db files
        sb_cols = {r[1] for r in cursor.execute("PRAGMA table_info(seed_bookings)")}
        if "username" not in sb_cols:
            cursor.execute("ALTER TABLE seed_bookings ADD COLUMN username TEXT DEFAULT 'farmer'")
        ch_cols = {r[1] for r in cursor.execute("PRAGMA table_info(chat_history)")}
        if "username" not in ch_cols:
            cursor.execute("ALTER TABLE chat_history ADD COLUMN username TEXT DEFAULT 'guest'")

        # 6. Pre-seed Default Users (Admin & Farmer)
        cursor.execute("SELECT COUNT(*) AS cnt FROM users")
        if cursor.fetchone()["cnt"] == 0:
            default_users = [
                ("admin", hash_password("admin123"), "admin", "Eswar (Super Admin)", "9848011223", "Konaseema"),
                ("eswar", hash_password("admin123"), "admin", "Eswar (Hatchery Owner)", "9848011223", "East Godavari"),
                ("farmer", hash_password("farmer123"), "user", "K. Venkata Rao", "9848022334", "Konaseema"),
                ("srinivas", hash_password("farmer123"), "user", "M. Srinivas", "9440123456", "Bapatla")
            ]
            cursor.executemany("""
                INSERT INTO users (username, password_hash, role, full_name, phone, district)
                VALUES (?, ?, ?, ?, ?, ?)
            """, default_users)

        # 7. Pre-seed initial bookings if empty
        cursor.execute("SELECT COUNT(*) AS cnt FROM seed_bookings")
        if cursor.fetchone()["cnt"] == 0:
            initial_bookings = [
                ("HS-2026-001", "farmer", "K. Venkata Rao", "9848022334", "Konaseema", "Litopenaeus vannamei", "PL12", 5.0, "2026-12-10", "VERIFIED_NEGATIVE", 200000.0, "CONFIRMED"),
                ("HS-2026-002", "farmer", "M. Ramakrishna", "9440188765", "Krishna", "Litopenaeus vannamei", "PL10", 3.5, "2026-12-12", "VERIFIED_NEGATIVE", 131250.0, "CONFIRMED"),
                ("HS-2026-003", "srinivas", "S. Narayana Murthy", "9849233441", "Bapatla", "Penaeus monodon", "PL15", 2.0, "2026-12-15", "VERIFIED_NEGATIVE", 150000.0, "PACKED"),
                ("HS-2026-004", "farmer", "B. Subba Rao", "9490123456", "Nellore", "Litopenaeus vannamei", "PL12", 4.0, "2026-12-18", "VERIFIED_NEGATIVE", 160000.0, "DISPATCHED")
            ]
            cursor.executemany("""
                INSERT INTO seed_bookings (booking_id, username, farmer_name, phone, district, species, pl_stage, quantity_lakhs, delivery_date, pcr_status, estimated_price_inr, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, initial_bookings)

        # 8. Pre-seed initial water log
        cursor.execute("SELECT COUNT(*) AS cnt FROM water_logs")
        if cursor.fetchone()["cnt"] == 0:
            cursor.execute("""
                INSERT INTO water_logs (tank_id, temperature, salinity, ph, dissolved_oxygen, ammonia, status, diagnosis)
                VALUES ('LRT-Tank-01', 28.5, 32.0, 8.1, 6.2, 0.04, 'OPTIMAL', 'All parameters within safe biological thresholds for shrimp larvae.')
            """)

        # 9. Pre-seed one Day 7 pending approval checkpoint for immediate HITL testing
        cursor.execute("SELECT COUNT(*) AS cnt FROM approval_requests")
        if cursor.fetchone()["cnt"] == 0:
            sample_order = {
                "farmer_name": "M. Srinivas",
                "phone": "9440123456",
                "district": "Bapatla",
                "species": "Litopenaeus vannamei",
                "pl_stage": "PL12",
                "quantity_lakhs": 4.0,
                "delivery_date": "2026-12-24",
                "discount_percent": 5.0,
                "rate_per_lakh_inr": 40000,
                "subtotal_inr": 160000.0,
                "discount_inr": 8000.0,
                "total_inr": 152000.0,
                "username": "srinivas"
            }
            sample_summary = "M. Srinivas (9440123456) · 4.0L Litopenaeus vannamei PL12 · Bapatla · 2026-12-24 · 5.0% off · Rs 152,000"
            cursor.execute("""
                INSERT INTO approval_requests (thread_id, username, source, raw_message, summary_line, order_json, current_node, status)
                VALUES (?, ?, ?, ?, ?, ?, 'owner_approval', 'PENDING')
            """, (
                "thread-demo-hitl-001",
                "srinivas",
                "ai_chat",
                "I'm M. Srinivas from Bapatla, phone 9440123456. Need 4 lakhs Vannamei PL12 for 2026-12-24 with 5% discount.",
                sample_summary,
                json.dumps(sample_order)
            ))

        conn.commit()

# ==============================================================================
# AUTHENTICATION & USER MANAGEMENT
# ==============================================================================

def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """Validates user credentials against hashed password and returns user info."""
    pwd_hash = hash_password(password)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, username, role, full_name, phone, district, created_at
            FROM users
            WHERE LOWER(username) = LOWER(?) AND password_hash = ?
        """, (username.strip(), pwd_hash))
        row = cursor.fetchone()
        return dict(row) if row else None

def register_user(username: str, password: str, full_name: str, phone: str = "", district: str = "Konaseema", role: str = "user") -> Optional[Dict[str, Any]]:
    """Registers a new user account with SHA-256 hashed password."""
    pwd_hash = hash_password(password)
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (username, password_hash, role, full_name, phone, district)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (username.strip().lower(), pwd_hash, role, full_name.strip(), phone.strip(), district))
            conn.commit()
            last_id = cursor.lastrowid
            cursor.execute("SELECT id, username, role, full_name, phone, district, created_at FROM users WHERE id = ?", (last_id,))
            return dict(cursor.fetchone())
    except sqlite3.IntegrityError:
        return None

def get_all_users() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role, full_name, phone, district, created_at FROM users ORDER BY id ASC")
        return [dict(row) for row in cursor.fetchall()]

# ==============================================================================
# CRUD OPERATIONS & HELPERS
# ==============================================================================

def add_booking(
    farmer_name: str,
    phone: str,
    district: str,
    species: str,
    pl_stage: str,
    quantity_lakhs: float,
    delivery_date: str,
    username: str = "farmer",
    booking_id: Optional[str] = None,
    pcr_status: str = "VERIFIED_NEGATIVE",
    status: str = "CONFIRMED",
    estimated_price_inr: Optional[float] = None,
) -> Dict[str, Any]:
    booking_id = booking_id or f"HS-{datetime.now().strftime('%y%m%d%H%M%S')}"
    unit_price = 400.0 if "vanna" in species.lower() else 750.0
    total_price = estimated_price_inr if estimated_price_inr is not None else quantity_lakhs * 100000 * (unit_price / 1000.0)

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO seed_bookings (booking_id, username, farmer_name, phone, district, species, pl_stage, quantity_lakhs, delivery_date, pcr_status, estimated_price_inr, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (booking_id, username, farmer_name, phone, district, species, pl_stage, quantity_lakhs, delivery_date, pcr_status, total_price, status))
        conn.commit()
        last_id = cursor.lastrowid
        cursor.execute("SELECT * FROM seed_bookings WHERE id = ?", (last_id,))
        return dict(cursor.fetchone())


# ==============================================================================
# DAY 7 HUMAN-IN-THE-LOOP APPROVAL CHECKPOINTS
# ==============================================================================

def create_approval_checkpoint(
    thread_id: str,
    username: str,
    source: str,
    raw_message: str,
    order_dict: Dict[str, Any],
    summary_line: str,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO approval_requests (thread_id, username, source, raw_message, summary_line, order_json, current_node, status)
            VALUES (?, ?, ?, ?, ?, ?, 'owner_approval', 'PENDING')
        """, (thread_id, username, source, raw_message, summary_line, json.dumps(order_dict)))
        conn.commit()
        last_id = cursor.lastrowid
        cursor.execute("SELECT * FROM approval_requests WHERE id = ?", (last_id,))
        row = dict(cursor.fetchone())
        row["order"] = json.loads(row["order_json"])
        return row


def get_approval_requests(username: Optional[str] = None, role: str = "admin", status: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        sql = "SELECT * FROM approval_requests WHERE 1=1"
        params: List[Any] = []
        if role != "admin" and username:
            sql += " AND LOWER(username) = LOWER(?)"
            params.append(username)
        if status:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY CASE WHEN status='PENDING' THEN 0 ELSE 1 END, id DESC"
        cursor.execute(sql, params)
        rows = []
        for r in cursor.fetchall():
            d = dict(r)
            try:
                d["order"] = json.loads(d["order_json"])
            except Exception:
                d["order"] = {}
            rows.append(d)
        return rows


def get_approval_by_thread(thread_id: str) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM approval_requests WHERE thread_id = ?", (thread_id,))
        row = cursor.fetchone()
        if not row:
            return None
        d = dict(row)
        try:
            d["order"] = json.loads(d["order_json"])
        except Exception:
            d["order"] = {}
        return d


def resolve_approval_checkpoint(
    thread_id: str,
    approved: bool,
    owner_note: str = "",
    decided_by: str = "eswar",
    booking_id: str = "",
    reply: str = "",
) -> Optional[Dict[str, Any]]:
    new_status = "APPROVED" if approved else "DECLINED"
    next_node = "operations" if approved else "decline"
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE approval_requests
            SET status = ?, current_node = ?, owner_note = ?, decided_by = ?,
                booking_id = ?, reply = ?, decided_at = CURRENT_TIMESTAMP
            WHERE thread_id = ?
        """, (new_status, next_node, owner_note, decided_by, booking_id, reply, thread_id))
        conn.commit()
    return get_approval_by_thread(thread_id)

def get_all_bookings() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM seed_bookings ORDER BY id DESC")
        return [dict(row) for row in cursor.fetchall()]

def get_user_bookings(username: str) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM seed_bookings
            WHERE LOWER(username) = LOWER(?) OR LOWER(farmer_name) LIKE LOWER(?)
            ORDER BY id DESC
        """, (username, f"%{username}%"))
        return [dict(row) for row in cursor.fetchall()]

def update_booking_status(booking_id: str, status: str, pcr_status: Optional[str] = None) -> bool:
    with get_connection() as conn:
        cursor = conn.cursor()
        if pcr_status:
            cursor.execute("""
                UPDATE seed_bookings
                SET status = ?, pcr_status = ?
                WHERE booking_id = ? OR id = ?
            """, (status, pcr_status, str(booking_id), str(booking_id)))
        else:
            cursor.execute("""
                UPDATE seed_bookings
                SET status = ?
                WHERE booking_id = ? OR id = ?
            """, (status, str(booking_id), str(booking_id)))
        conn.commit()
        return cursor.rowcount > 0

def delete_booking(booking_id: Any) -> bool:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM seed_bookings WHERE id = ? OR booking_id = ?", (str(booking_id), str(booking_id)))
        conn.commit()
        return cursor.rowcount > 0

def add_water_log(tank_id: str, temp: float, sal: float, ph: float, do: float, ammonia: float, status: str, diagnosis: str) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO water_logs (tank_id, temperature, salinity, ph, dissolved_oxygen, ammonia, status, diagnosis)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (tank_id, temp, sal, ph, do, ammonia, status, diagnosis))
        conn.commit()
        last_id = cursor.lastrowid
        cursor.execute("SELECT * FROM water_logs WHERE id = ?", (last_id,))
        return dict(cursor.fetchone())

def get_recent_water_logs(limit: int = 20) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM water_logs ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]

def add_batch_calculation(tank_count: int, tank_volume: float, density: float, survival_rate: float) -> Dict[str, Any]:
    total_vol = tank_count * tank_volume
    initial_nauplii = total_vol * density
    pl_output = initial_nauplii * (survival_rate / 100.0)
    batch_code = f"BATCH-{datetime.now().strftime('%y%m%d%H%M')}"

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO batch_production (batch_code, tank_count, tank_volume_liters, stocking_density, total_water_volume_liters, initial_nauplii_stocked, survival_rate_percent, estimated_pl_production)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (batch_code, tank_count, tank_volume, density, total_vol, initial_nauplii, survival_rate, pl_output))
        conn.commit()
        last_id = cursor.lastrowid
        cursor.execute("SELECT * FROM batch_production WHERE id = ?", (last_id,))
        return dict(cursor.fetchone())

def get_recent_batch_calculations(limit: int = 10) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM batch_production ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]

def log_chat_message(role: str, message: str, department: str = "", intent: str = "", session_id: str = "default_session", username: str = "guest"):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO chat_history (session_id, username, role, department, intent, message)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (session_id, username, role, department, intent, message))
        conn.commit()

def get_chat_history(session_id: str = "default_session", limit: int = 50) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM chat_history WHERE session_id = ? ORDER BY id ASC LIMIT ?", (session_id, limit))
        return [dict(row) for row in cursor.fetchall()]

def execute_custom_sql(query: str) -> Dict[str, Any]:
    """Executes a custom SELECT query safely and returns column headers and rows."""
    q_strip = query.strip()
    if not q_strip.upper().startswith("SELECT"):
        return {"error": "Only SELECT queries are permitted in the web SQL runner for safety."}
    
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(query)
            columns = [col[0] for col in cursor.description] if cursor.description else []
            rows = [list(row) for row in cursor.fetchall()]
            return {"columns": columns, "rows": rows, "count": len(rows)}
        except Exception as e:
            return {"error": str(e)}

def get_database_stats() -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) AS total_bookings, COALESCE(SUM(quantity_lakhs), 0) AS total_lakhs, COALESCE(SUM(estimated_price_inr), 0) AS total_revenue FROM seed_bookings")
        b_stats = dict(cursor.fetchone())

        cursor.execute("SELECT COUNT(*) AS total_users FROM users")
        u_stats = dict(cursor.fetchone())

        cursor.execute("SELECT COUNT(*) AS total_water_logs FROM water_logs")
        w_stats = dict(cursor.fetchone())

        cursor.execute("SELECT COUNT(*) AS total_batches FROM batch_production")
        p_stats = dict(cursor.fetchone())

        cursor.execute("SELECT COUNT(*) AS total_chats FROM chat_history")
        c_stats = dict(cursor.fetchone())

        cursor.execute("SELECT COUNT(*) AS pending_approvals FROM approval_requests WHERE status = 'PENDING'")
        a_stats = dict(cursor.fetchone())

        return {
            "total_bookings": b_stats["total_bookings"],
            "total_lakhs": round(b_stats["total_lakhs"], 2),
            "total_revenue_inr": round(b_stats["total_revenue"], 2),
            "total_users": u_stats["total_users"],
            "total_water_logs": w_stats["total_water_logs"],
            "total_batches": p_stats["total_batches"],
            "total_chats": c_stats["total_chats"],
            "pending_approvals": a_stats["pending_approvals"],
            "db_path": DB_PATH,
            "db_size_kb": round(os.path.getsize(DB_PATH) / 1024, 2) if os.path.exists(DB_PATH) else 0
        }

# Initialize on import
init_db()
