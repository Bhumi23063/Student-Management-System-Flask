import sqlite3


def create_database():

    conn = sqlite3.connect("database/students.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        -- Personal Information
        name TEXT NOT NULL,
        usn TEXT UNIQUE NOT NULL,
        gender TEXT NOT NULL,
        dob TEXT NOT NULL,
        blood_group TEXT NOT NULL,

        -- Contact Information
        email TEXT NOT NULL,
        phone TEXT NOT NULL,
        address TEXT NOT NULL,
        city TEXT NOT NULL,
        state TEXT NOT NULL,
        pincode TEXT NOT NULL,

        -- Academic Information
        department TEXT NOT NULL,
        semester INTEGER NOT NULL,
        section TEXT NOT NULL,
        batch TEXT NOT NULL,

        -- Parent Details
        father_name TEXT NOT NULL,
        mother_name TEXT NOT NULL,
        parent_phone TEXT NOT NULL,

        -- Professional Details
        github TEXT,
        linkedin TEXT

    )
    """)

    conn.commit()
    conn.close()


create_database()