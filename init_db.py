import sqlite3
import os
from datetime import datetime

DB_NAME = "fake_profiles.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")

    # 1. Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) UNIQUE,
            full_name VARCHAR(100),
            email VARCHAR(100),
            role VARCHAR(20) DEFAULT 'Guest',
            join_date DATE,
            account_type VARCHAR(20) DEFAULT 'Unknown'
        )
    ''')
    
    # Check if 'role' column exists (Migration for existing DBs)
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'role' not in columns:
        print("Migrating: Adding 'role' column to users table...")
        cursor.execute("ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'Guest'")

    # 2. Profile Features
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS profile_features (
            feature_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            bio_length INTEGER,
            num_posts INTEGER,
            avg_post_length FLOAT,
            num_friends INTEGER,
            activity_freq FLOAT,
            linguistic_score FLOAT,
            network_density FLOAT,
            last_active DATE,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
    ''')

    # 3. Detection Results
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS detection_results (
            result_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            predicted_label VARCHAR(10),
            probability_score FLOAT,
            detected_on DATETIME,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
    ''')

    # Seed Data
    print("Seeding Enterprise Data...")
    
    # Sample Test Data (Roles: Admin, Employee, Manager, Customer, Guest)
    users = [
        (1, 'admin_chief', 'Chief Admin', 'admin@fakeguard.com', 'Admin', '2023-01-01', 'Genuine'),
        (2, 'emp_sarah', 'Sarah Connor', 'sarah@corp.com', 'Employee', '2025-02-05', 'Genuine'),
        (3, 'manager_mike', 'Mike Ross', 'mike@corp.com', 'Manager', '2022-05-12', 'Genuine'),
        (4, 'cust_john', 'John Wick', 'john@gmail.com', 'Customer', '2025-01-20', 'Genuine'),
        (5, 'guest_99', 'Ghost Guest', 'guest@temp.com', 'Guest', '2021-11-30', 'Fake'),
        (6, 'bot_user_1', 'Automated Bot', 'bot1@spam.com', 'Guest', '2025-03-15', 'Fake'),
        (7, 'cust_alice', 'Alice Wonderland', 'alice@mail.com', 'Customer', '2022-08-22', 'Genuine'),
        (8, 'emp_dave', 'Dave Miller', 'dave@corp.com', 'Employee', '2025-04-02', 'Genuine'),
        (9, 'manager_lisa', 'Lisa Ray', 'lisa@corp.com', 'Manager', '2023-06-10', 'Genuine'),
        (10, 'fake_agent', 'Agent Smith', 'smith@matrix.com', 'Guest', '2025-02-28', 'Fake')
    ]

    for u in users:
        cursor.execute("SELECT user_id FROM users WHERE username = ?", (u[1],))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (user_id, username, full_name, email, role, join_date, account_type) VALUES (?,?,?,?,?,?,?)", u)
        else:
            # Update role for existing users
            cursor.execute("UPDATE users SET role = ? WHERE username = ?", (u[4], u[1]))

    # Detection Results (Scoring to create Low, Medium, High, Critical risks)
    results = [
        (1, 1, 'Genuine', 0.10, '2026-02-01 12:00:00'),
        (2, 2, 'Genuine', 0.40, '2026-02-02 12:05:00'),
        (3, 3, 'Genuine', 0.05, '2026-02-03 12:10:00'),
        (4, 4, 'Genuine', 0.60, '2026-02-04 12:15:00'),
        (5, 5, 'Fake', 0.85, '2026-02-05 12:20:00'),
        (6, 6, 'Fake', 0.95, '2026-02-06 12:25:00'),
        (7, 7, 'Genuine', 0.20, '2026-02-07 12:30:00'),
        (8, 8, 'Genuine', 0.35, '2026-02-08 12:35:00'),
        (9, 9, 'Genuine', 0.15, '2026-02-09 12:40:00'),
        (10, 10, 'Fake', 0.78, '2026-02-10 12:45:00')
    ]
    
    for r in results:
        cursor.execute("SELECT result_id FROM detection_results WHERE result_id = ?", (r[0],))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO detection_results VALUES (?,?,?,?,?)", r)

    conn.commit()
    conn.close()
    print("Database Initialized and Migrated.")

if __name__ == "__main__":
    init_db()
