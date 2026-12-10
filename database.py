"""الاتصال بقاعدة البيانات وإنشاء الجداول."""
import sqlite3

from flask import g

from config import DB_PATH, DEFAULT_WEIGHTS

# المواد الأساسية اللي بتتضاف تلقائيًا أول مرة (لو جدول المواد فاضي)
SEED_COURSES = [
    "Communication and Presentation Skills",
    "Data Structures",
    "Digital Logic Design",
    "Introduction to IS",
    "Linear Algebra",
    "Statistical Analysis",
]


def get_db():
    """يرجّع اتصال واحد بقاعدة البيانات لكل طلب."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def seed_courses(db):
    """يضيف المواد الأساسية بأوزانها الافتراضية، بس لو الجدول لسه فاضي."""
    if db.execute("SELECT COUNT(*) FROM courses").fetchone()[0]:
        return 0
    for name in SEED_COURSES:
        cur = db.execute("INSERT INTO courses (name, doctor) VALUES (?, '')", (name,))
        for category, weight in DEFAULT_WEIGHTS.items():
            db.execute(
                "INSERT OR REPLACE INTO weights (course_id, category, weight) VALUES (?, ?, ?)",
                (cur.lastrowid, category, weight),
            )
    return len(SEED_COURSES)


def init_db():
    """ينشئ الجداول لو مش موجودة، ويضيف المواد الأساسية أول مرة."""
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            doctor TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS weights (
            course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            category TEXT NOT NULL,
            weight REAL NOT NULL,
            PRIMARY KEY (course_id, category)
        );
        CREATE TABLE IF NOT EXISTS grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            category TEXT NOT NULL,
            title TEXT DEFAULT '',
            score REAL NOT NULL,
            max_score REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            day TEXT NOT NULL,
            present INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            due TEXT DEFAULT '',
            done INTEGER NOT NULL DEFAULT 0
        );
        """
    )
    seed_courses(db)
    db.commit()
    db.close()
