-- SQLite schema for a fresh local installation. Existing databases are preserved.
CREATE TABLE IF NOT EXISTS user (
    id INTEGER PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME
);
CREATE TABLE IF NOT EXISTS scan_history (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    disease VARCHAR(100) NOT NULL,
    confidence FLOAT NOT NULL,
    image_path VARCHAR(200) NOT NULL,
    date DATETIME NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_scan_history_user_id ON scan_history (user_id);
