import sqlite3
import os
import bcrypt

from datetime import datetime

DB = os.getenv("DATABASE_PATH", "data/snap_checking.db")

os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)


def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():

    con = connect()

    con.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password_hash BLOB,
        role TEXT,
        active INTEGER DEFAULT 1
    )
    """)

    con.execute("""
    CREATE TABLE IF NOT EXISTS snap_checks(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cnic TEXT NOT NULL,
        district TEXT,
        station TEXT,
        location TEXT,
        officer TEXT,
        pcnf TEXT,
        rank TEXT,
        purpose TEXT,
        remarks TEXT,
        latitude REAL,
        longitude REAL,
        verification_status TEXT,
        verification_reference TEXT,
        verification_mode TEXT,
        duplicate_alert INTEGER DEFAULT 0,
        created_by TEXT,
        created_at TEXT
    )
    """)

    con.execute("""
    CREATE TABLE IF NOT EXISTS audit(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        action TEXT,
        details TEXT,
        created_at TEXT
    )
    """)

    con.commit()
    con.close()


def create_user(username, password, role="operator"):

    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")

    hashed = bcrypt.hashpw(
        password.encode(),
        bcrypt.gensalt()
    )

    con = connect()

    con.execute("""
    INSERT INTO users(username,password_hash,role)
    VALUES(?,?,?)
    """, (username, hashed, role))

    con.commit()
    con.close()


def authenticate_user(username, password):

    con = connect()

    user = con.execute("""
    SELECT * FROM users
    WHERE username=? AND active=1
    """, (username,)).fetchone()

    con.close()

    if user and bcrypt.checkpw(
        password.encode(),
        user["password_hash"]
    ):
        return {
            "username": user["username"],
            "role": user["role"]
        }

    return None


def save_record(data):

    con = connect()

    fields = [
        "cnic", "district", "station", "location",
        "officer", "pcnf", "rank", "purpose", "remarks",
        "latitude", "longitude", "verification_status",
        "verification_reference", "verification_mode",
        "duplicate_alert", "created_by"
    ]

    values = [data.get(x) for x in fields]

    placeholders = ",".join(["?"] * len(fields))

    sql = f"""
    INSERT INTO snap_checks
    ({",".join(fields)},created_at)
    VALUES ({placeholders},?)
    """

    cur = con.execute(
        sql,
        values + [datetime.now().isoformat(timespec="seconds")]
    )

    record_id = cur.lastrowid

    con.commit()
    con.close()

    return record_id


def get_records(cnic=None, district=None, officer=None):

    con = connect()

    sql = "SELECT * FROM snap_checks WHERE 1=1"
    args = []

    if cnic:
        sql += " AND cnic LIKE ?"
        args.append("%" + cnic + "%")

    if district:
        sql += " AND district=?"
        args.append(district)

    if officer:
        sql += " AND officer LIKE ?"
        args.append("%" + officer + "%")

    sql += " ORDER BY id DESC"

    rows = con.execute(sql, args).fetchall()

    con.close()

    return [dict(row) for row in rows]


def get_dashboard():

    con = connect()

    total = con.execute(
        "SELECT COUNT(*) FROM snap_checks"
    ).fetchone()[0]

    today = con.execute(
        "SELECT COUNT(*) FROM snap_checks WHERE date(created_at)=date('now','localtime')"
    ).fetchone()[0]

    duplicates = con.execute(
        "SELECT COUNT(*) FROM snap_checks WHERE duplicate_alert=1"
    ).fetchone()[0]

    districts = con.execute("""
    SELECT district, COUNT(*)
    FROM snap_checks
    GROUP BY district
    """).fetchall()

    con.close()

    return {
        "total": total,
        "today": today,
        "duplicates": duplicates,
        "districts": [tuple(x) for x in districts]
    }


def audit_log(username, action, details):

    con = connect()

    con.execute("""
    INSERT INTO audit(username,action,details,created_at)
    VALUES(?,?,?,?)
    """, (
        username,
        action,
        details,
        datetime.now().isoformat(timespec="seconds")
    ))

    con.commit()
    con.close()
