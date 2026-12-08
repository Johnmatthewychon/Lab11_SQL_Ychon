import sqlite3
import csv
from pathlib import Path

BASE = Path(__file__).parent
DB_PATH = BASE / "data" / "students.db"
OUTPUT = BASE / "output"

OUTPUT.mkdir(exist_ok=True)
DB_PATH.parent.mkdir(exist_ok=True)

def connect_db():
    return sqlite3.connect(DB_PATH)

def initialize_database():
    with connect_db() as conn:
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            course TEXT NOT NULL,
            year_level INTEGER NOT NULL
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            course_code TEXT PRIMARY KEY,
            description TEXT NOT NULL
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            student_id INTEGER,
            course_code TEXT,
            PRIMARY KEY (student_id, course_code),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (course_code) REFERENCES courses(course_code)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Present','Absent')),
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
        """)

        course_data = [
            ("BS ECE", "Electronics and Communications Engineering"),
            ("BS EE", "Electrical Engineering"),
            ("BS COE", "Computer Engineering"),
            ("BS CE", "Civil Engineering"),
            ("BS ME", "Mechanical Engineering")
        ]

        cursor.executemany("""
        INSERT OR IGNORE INTO courses VALUES (?, ?)
        """, course_data)

        sample_students = [
            ("Anna Reyes", "BS ECE", 1),
            ("Carlos Dela Cruz", "BS CE", 2),
            ("Mika Santos", "BS ECE", 1),
            ("John Ychon", "BS ECE", 1),
            ("Maria Garcia", "BS EE", 2),
            ("Mark Rivera", "BS COE", 3),
            ("Sofia Cruz", "BS ME", 1),
            ("Daniel Ramos", "BS CE", 4),
            ("Angela Flores", "BS EE", 2),
            ("Joshua Lim", "BS COE", 1)
        ]

        cursor.executemany("""
        INSERT INTO students (full_name, course, year_level)
        SELECT ?, ?, ?
        WHERE NOT EXISTS (
            SELECT 1 FROM students WHERE full_name = ?
        )
        """, [(*s, s[0]) for s in sample_students])

        conn.commit()

def display_students():
    with connect_db() as conn:
        rows = conn.execute(
            "SELECT * FROM students ORDER BY id"
        ).fetchall()
        print("\n=== STUDENT RECORDS ===")
        for row in rows:
            print(row)

def add_student():
    name = input("Full name: ").strip()
    course = input("Course: ").strip().upper()

    try:
        year = int(input("Year level: "))
        if not name or year < 1 or year > 5:
            raise ValueError
    except ValueError:
        print("Invalid student information.")
        return

    with connect_db() as conn:
        conn.execute("""
        INSERT INTO students (full_name, course, year_level)
        VALUES (?, ?, ?)
        """, (name, course, year))
        conn.commit()
    print("Student successfully added.")

def update_student():
    try:
        student_id = int(input("Student ID: "))
        year = int(input("New year level: "))
    except ValueError:
        print("Invalid input.")
        return

    with connect_db() as conn:
        cursor = conn.execute("""
        UPDATE students SET year_level = ?
        WHERE id = ?
        """, (year, student_id))
        conn.commit()
        print("Student updated." if cursor.rowcount else "Student not found.")

def delete_student():
    try:
        student_id = int(input("Student ID: "))
    except ValueError:
        print("Invalid ID.")
        return

    with connect_db() as conn:
        conn.execute("DELETE FROM enrollments WHERE student_id = ?", (student_id,))
        conn.execute("DELETE FROM attendance WHERE student_id = ?", (student_id,))
        cursor = conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
        print("Student deleted." if cursor.rowcount else "Student not found.")

def statistics():
    with connect_db() as conn:
        cursor = conn.cursor()
        print("\n=== DATABASE STATISTICS ===")
        cursor.execute("SELECT COUNT(*) FROM students")
        print("Total students:", cursor.fetchone()[0])
        cursor.execute("SELECT AVG(year_level) FROM students")
        print("Average year level:", cursor.fetchone()[0])
        cursor.execute("""
        SELECT course, COUNT(*) FROM students GROUP BY course
        """)
        print("Students per course:", cursor.fetchall())

def search_students():
    keyword = input("Enter name to search: ").strip()
    with connect_db() as conn:
        rows = conn.execute("""
        SELECT * FROM students WHERE full_name LIKE ?
        """, (f"%{keyword}%",)).fetchall()
        for row in rows:
            print(row)
        if not rows:
            print("No matching records.")

def export_csv():
    with connect_db() as conn:
        rows = conn.execute("SELECT * FROM students").fetchall()

    path = OUTPUT / "students_export.csv"
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["ID", "Full Name", "Course", "Year Level"])
        writer.writerows(rows)

    print("Export completed:", path)

def course_join():
    with connect_db() as conn:
        rows = conn.execute("""
        SELECT s.full_name, s.course, c.description
        FROM students s
        JOIN courses c ON s.course = c.course_code
        ORDER BY s.full_name ASC
        """).fetchall()

        print("\n=== STUDENT COURSE DETAILS ===")
        for row in rows:
            print(row)

def enroll_student():
    try:
        student_id = int(input("Student ID: "))
        course = input("Course code: ").strip().upper()
    except ValueError:
        print("Invalid ID.")
        return

    with connect_db() as conn:
        try:
            conn.execute("""
            INSERT INTO enrollments VALUES (?, ?)
            """, (student_id, course))
            conn.commit()
            print("Enrollment successful.")
        except sqlite3.IntegrityError:
            print("Invalid student/course or duplicate enrollment.")

def record_attendance():
    try:
        student_id = int(input("Student ID: "))
        date = input("Date (YYYY-MM-DD): ").strip()
        status = input("Present or Absent: ").strip().title()

        if status not in ("Present", "Absent"):
            raise ValueError

        with connect_db() as conn:
            conn.execute("""
            INSERT INTO attendance (student_id, attendance_date, status)
            VALUES (?, DATE(?), ?)
            """, (student_id, date, status))
            conn.commit()
        print("Attendance recorded.")
    except (ValueError, sqlite3.IntegrityError):
        print("Invalid attendance details.")

def show_attendance():
    with connect_db() as conn:
        rows = conn.execute("""
        SELECT s.full_name, DATE(a.attendance_date), a.status
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        ORDER BY a.attendance_date
        """).fetchall()
        for row in rows:
            print(row)

def main():
    initialize_database()

    while True:
        print("""
========= LAB 11 SQL SYSTEM =========
1. View Students
2. Add Student
3. Update Student
4. Delete Student
5. Search Students
6. Statistics
7. Export CSV
8. Course JOIN
9. Enroll Student
10. Record Attendance
11. View Attendance
0. Exit
=====================================
""")
        choice = input("Select option: ").strip()

        actions = {
            "1": display_students,
            "2": add_student,
            "3": update_student,
            "4": delete_student,
            "5": search_students,
            "6": statistics,
            "7": export_csv,
            "8": course_join,
            "9": enroll_student,
            "10": record_attendance,
            "11": show_attendance
        }

        if choice == "0":
            print("Database program closed.")
            break

        action = actions.get(choice)
        if action:
            action()
        else:
            print("Invalid option.")

if __name__ == "__main__":
    main()
