CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    gender TEXT,
    location TEXT,
    dob DATE,
    terms_accepted BOOLEAN NOT NULL DEFAULT 1
);