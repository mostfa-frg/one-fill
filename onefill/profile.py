"""Only user-approved answers belong in memory."""

import re
import sqlite3
from pathlib import Path

FIELDS = {
    "full name": ["name", "your full name", "legal name", "الاسم بالكامل", "الاسم"],
    "first name": ["given name", "الاسم الأول"],
    "last name": ["surname", "family name"],
    "email": ["email address", "e mail", "your email", "البريد الإلكتروني"],
    "phone": ["mobile", "phone number", "mobile number", "telephone", "رقم الهاتف"],
    "university": ["school", "college", "institution", "university name", "الجامعة"],
    "major": ["field of study", "specialization", "التخصص"],
    "graduation year": ["expected graduation year", "year of graduation", "سنة التخرج"],
    "linkedin": ["linkedin profile", "linkedin url", "linkedin profile url"],
    "github": ["github profile", "github url", "github profile url"],
    "portfolio": ["portfolio url", "portfolio link"],
    "cv link": ["resume link", "cv url", "resume url"],
    "experience summary": ["work experience summary", "professional summary"],
    "skills": ["technical skills", "المهارات"],
    "city": ["current city", "المدينة"],
    "address": ["street address", "العنوان"],
    "country": ["country of residence", "الدولة"],
}


def normalize(s):
    return " ".join(re.sub(r"[_\W]+", " ", s.casefold()).split())


ALIASES = {
    normalize(alias): key for key, names in FIELDS.items() for alias in [key, *names]
}


def key_for(label):
    question = normalize(label)
    return ALIASES.get(question, "custom/" + question)


def database(demo=False):
    folder = Path.home() / ".onefill"
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / ("demo.sqlite3" if demo else "profile.sqlite3")
    path.touch(mode=0o600, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute(
        "CREATE TABLE IF NOT EXISTS answers (name TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    if demo:
        with db:
            db.executemany(
                "INSERT OR IGNORE INTO answers VALUES (?,?)",
                [
                    ("full name", "Alex Example"),
                    ("email", "alex@example.org"),
                    ("major", "Computer Science"),
                    ("graduation year", "2027"),
                    ("skills", "Python, SQL, Playwright"),
                ],
            )
    return db


def save(db, key, value):
    with db:
        if value:
            db.execute("INSERT OR REPLACE INTO answers VALUES (?,?)", (key, value))
        else:
            db.execute("DELETE FROM answers WHERE name=?", (key,))


def read(db):
    return dict(db.execute("SELECT name, value FROM answers"))
