from flask import Flask, render_template, request, redirect, make_response
import os
from werkzeug.utils import secure_filename
import io

from flask import Flask, render_template, request, redirect, make_response

import sqlite3
import csv

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer
)

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER
app = Flask(__name__)

DATABASE = "database/students.db"


# -----------------------------------
# Home
# -----------------------------------
@app.route("/")
def home():
    return render_template("index.html")

# -----------------------------------
# Dashboard
# -----------------------------------
@app.route("/dashboard")
def dashboard():

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # Total Students
    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    # Total Departments
    cursor.execute("SELECT COUNT(DISTINCT department) FROM students")
    total_departments = cursor.fetchone()[0]

    # Male Students
    cursor.execute("SELECT COUNT(*) FROM students WHERE gender='Male'")
    male_students = cursor.fetchone()[0]

    # Female Students
    cursor.execute("SELECT COUNT(*) FROM students WHERE gender='Female'")
    female_students = cursor.fetchone()[0]

    # Other Students
    cursor.execute("SELECT COUNT(*) FROM students WHERE gender='Other'")
    other_students = cursor.fetchone()[0]

    # Average Semester
    cursor.execute("SELECT COUNT(*) FROM students WHERE semester IN (7,8)")
    final_year_students = cursor.fetchone()[0]

    # Department Statistics
    cursor.execute("""
        SELECT department, COUNT(*)
        FROM students
        GROUP BY department
    """)

    department_stats = cursor.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_departments=total_departments,
        male_students=male_students,
        female_students=female_students,
        other_students=other_students,
        final_year_students=final_year_students,
        department_stats=department_stats
    )

# -----------------------------------
# Students
# -----------------------------------
@app.route("/students")
def students():

    search = request.args.get("search", "")
    department = request.args.get("department", "")
    sort = request.args.get("sort", "")

    page = request.args.get("page", 1, type=int)
    per_page = 75
    offset = (page - 1) * per_page

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    query = "SELECT * FROM students WHERE 1=1"
    params = []

    # Search
    if search:
        query += """
        AND (
            name LIKE ?
            OR usn LIKE ?
            OR department LIKE ?
            OR semester LIKE ?
            OR city LIKE ?
            OR state LIKE ?
            OR section LIKE ?
        )
        """

        params.extend([
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%",
            "%" + search + "%"
        ])

    # Department Filter
    if department:
        query += " AND department=?"
        params.append(department)

    # Sorting

    if sort == "name":
        query += " ORDER BY name ASC"

    elif sort == "semester":
        query += " ORDER BY semester ASC"

    elif sort == "department":
        query += " ORDER BY department ASC"

    # Count total students

    count_query = query.replace("SELECT *", "SELECT COUNT(*)")

    cursor.execute(count_query, params)

    total_students = cursor.fetchone()[0]

    # Fetch current page

    query += " LIMIT ? OFFSET ?"

    params.append(per_page)
    params.append(offset)

    cursor.execute(query, params)

    students = cursor.fetchall()

    # Calculate pages

    import math

    total_pages = math.ceil(total_students / per_page)

    conn.close()

    return render_template(

        "students.html",

        students=students,

        search=search,

        department=department,

        sort=sort,

        page=page,

        total_pages=total_pages

    )

# -----------------------------------
# Export Students CSV
# -----------------------------------
@app.route("/export-csv")
def export_csv():

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM students")

    students = cursor.fetchall()

    conn.close()

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([

        "ID",
        "Name",
        "USN",
        "Gender",
        "DOB",
        "Blood Group",
        "Email",
        "Phone",
        "Address",
        "City",
        "State",
        "Pincode",
        "Department",
        "Semester",
        "Section",
        "Batch",
        "Father Name",
        "Mother Name",
        "Parent Phone",
        "GitHub",
        "LinkedIn"

    ])

    for student in students:
        writer.writerow(student)

    output.seek(0)

    return Response(

        output,

        mimetype="text/csv",

        headers={

            "Content-Disposition":
            "attachment; filename=students.csv"

        }

    )

@app.route("/export-pdf")
def export_pdf():

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT
        name,
        usn,
        department,
        semester,
        section,
        city,
        phone
    FROM students
    """)

    students = cursor.fetchall()

    conn.close()

    buffer = io.BytesIO()

    pdf = SimpleDocTemplate(buffer, pagesize=A4)

    data = [[
        "Name",
        "USN",
        "Department",
        "Semester",
        "Section",
        "City",
        "Phone"
    ]]

    for student in students:
        data.append(list(student))

    table = Table(data)

    table.setStyle(TableStyle([

        ("BACKGROUND", (0,0), (-1,0), colors.black),

        ("TEXTCOLOR", (0,0), (-1,0), colors.white),

        ("GRID", (0,0), (-1,-1), 1, colors.black),

        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),

        ("BACKGROUND", (0,1), (-1,-1), colors.beige),

        ("ALIGN", (0,0), (-1,-1), "CENTER"),

        ("BOTTOMPADDING", (0,0), (-1,0), 10)

    ]))

    pdf.build([table])

    buffer.seek(0)

    response = make_response(buffer.read())

    response.headers["Content-Type"] = "application/pdf"

    response.headers["Content-Disposition"] = \
        "attachment; filename=students.pdf"

    return response

# -----------------------------------
# Add Student
# -----------------------------------
@app.route("/add-student", methods=["GET", "POST"])
def add_student():

    if request.method == "POST":

        # Personal
        name = request.form["name"]
        usn = request.form["usn"]
        gender = request.form["gender"]
        dob = request.form["dob"]
        blood_group = request.form["blood_group"]

        # Contact
        email = request.form["email"]
        phone = request.form["phone"]
        address = request.form["address"]
        city = request.form["city"]
        state = request.form["state"]
        pincode = request.form["pincode"]

        # Academic
        department = request.form["department"]
        semester = request.form["semester"]
        section = request.form["section"]
        batch = request.form["batch"]

        # Parent
        father_name = request.form["father_name"]
        mother_name = request.form["mother_name"]
        parent_phone = request.form["parent_phone"]

        # Professional
        github = request.form["github"]
        linkedin = request.form["linkedin"]

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO students (
                name,
                usn,
                gender,
                dob,
                blood_group,
                email,
                phone,
                address,
                city,
                state,
                pincode,
                department,
                semester,
                section,
                batch,
                father_name,
                mother_name,
                parent_phone,
                github,
                linkedin
            )
            VALUES (
                ?,?,?,?,?,?,
                ?,?,?,?,?,?,
                ?,?,?,?,?,?,
                ?,?
            )
        """, (
            name,
            usn,
            gender,
            dob,
            blood_group,
            email,
            phone,
            address,
            city,
            state,
            pincode,
            department,
            semester,
            section,
            batch,
            father_name,
            mother_name,
            parent_phone,
            github,
            linkedin
        ))

        conn.commit()
        conn.close()

        return redirect("/students")

    return render_template("add_students.html")
# -----------------------------------
# Edit Student
# -----------------------------------
@app.route("/edit-student/<int:id>", methods=["GET", "POST"])
def edit_student(id):

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    if request.method == "POST":

        # Personal
        name = request.form["name"]
        usn = request.form["usn"]
        gender = request.form["gender"]
        dob = request.form["dob"]
        blood_group = request.form["blood_group"]

        # Contact
        email = request.form["email"]
        phone = request.form["phone"]
        address = request.form["address"]
        city = request.form["city"]
        state = request.form["state"]
        pincode = request.form["pincode"]

        # Academic
        department = request.form["department"]
        semester = request.form["semester"]
        section = request.form["section"]
        batch = request.form["batch"]

        # Parent
        father_name = request.form["father_name"]
        mother_name = request.form["mother_name"]
        parent_phone = request.form["parent_phone"]

        # Professional
        github = request.form["github"]
        linkedin = request.form["linkedin"]

        cursor.execute("""
        UPDATE students
        SET

            name=?,
            usn=?,
            gender=?,
            dob=?,
            blood_group=?,

            email=?,
            phone=?,
            address=?,
            city=?,
            state=?,
            pincode=?,

            department=?,
            semester=?,
            section=?,
            batch=?,

            father_name=?,
            mother_name=?,
            parent_phone=?,

            github=?,
            linkedin=?

        WHERE id=?

        """,

        (

            name,
            usn,
            gender,
            dob,
            blood_group,

            email,
            phone,
            address,
            city,
            state,
            pincode,

            department,
            semester,
            section,
            batch,

            father_name,
            mother_name,
            parent_phone,

            github,
            linkedin,

            id

        ))

        conn.commit()
        conn.close()

        return redirect("/students")

    cursor.execute(
        "SELECT * FROM students WHERE id=?",
        (id,)
    )

    student = cursor.fetchone()

    conn.close()

    return render_template(
        "edit_student.html",
        student=student
    )


# -----------------------------------
# Student Profile
# -----------------------------------
@app.route("/student-profile/<int:id>")
def student_profile(id):

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM students WHERE id=?",
        (id,)
    )

    student = cursor.fetchone()

    conn.close()

    return render_template(
        "student_profile.html",
        student=student
    )

@app.route("/download-pdf/<int:id>")
def download_pdf(id):

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM students WHERE id=?",
        (id,)
    )

    student = cursor.fetchone()

    conn.close()

    if student is None:
        return "Student Not Found"

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(buffer, pagesize=A4)

    styles = getSampleStyleSheet()

    title = styles["Heading1"]
    title.alignment = TA_CENTER

    heading = styles["Heading2"]

    normal = styles["BodyText"]

    elements = []

    elements.append(
        Paragraph("STUDENT PROFILE", title)
    )

    elements.append(Spacer(1, 20))

    # -----------------------------
    # Personal Information
    # -----------------------------

    elements.append(
        Paragraph("<b>Personal Information</b>", heading)
    )

    data = [

        ["Name", student[1]],
        ["USN", student[2]],
        ["Gender", student[3]],
        ["Date of Birth", student[4]],
        ["Blood Group", student[5]]

    ]

    table = Table(data, colWidths=[150, 300])

    table.setStyle(TableStyle([

        ("GRID",(0,0),(-1,-1),1,colors.black),
        ("BACKGROUND",(0,0),(0,-1),colors.lightgrey),
        ("FONTNAME",(0,0),(-1,-1),"Helvetica"),
        ("BOTTOMPADDING",(0,0),(-1,-1),8)

    ]))

    elements.append(table)

    elements.append(Spacer(1,20))

    # -----------------------------
    # Contact Information
    # -----------------------------

    elements.append(
        Paragraph("<b>Contact Information</b>", heading)
    )

    data = [

        ["Email", student[6]],
        ["Phone", student[7]],
        ["Address", student[8]],
        ["City", student[9]],
        ["State", student[10]],
        ["Pincode", student[11]]

    ]

    table = Table(data, colWidths=[150,300])

    table.setStyle(TableStyle([

        ("GRID",(0,0),(-1,-1),1,colors.black),
        ("BACKGROUND",(0,0),(0,-1),colors.lightgrey),
        ("BOTTOMPADDING",(0,0),(-1,-1),8)

    ]))

    elements.append(table)

    elements.append(Spacer(1,20))

    # -----------------------------
    # Academic
    # -----------------------------

    elements.append(
        Paragraph("<b>Academic Information</b>", heading)
    )

    data = [

        ["Department", student[12]],
        ["Semester", student[13]],
        ["Section", student[14]],
        ["Batch", student[15]]

    ]

    table = Table(data, colWidths=[150,300])

    table.setStyle(TableStyle([

        ("GRID",(0,0),(-1,-1),1,colors.black),
        ("BACKGROUND",(0,0),(0,-1),colors.lightgrey),
        ("BOTTOMPADDING",(0,0),(-1,-1),8)

    ]))

    elements.append(table)

    elements.append(Spacer(1,20))

    # -----------------------------
    # Parent Details
    # -----------------------------

    elements.append(
        Paragraph("<b>Parent Details</b>", heading)
    )

    data = [

        ["Father", student[16]],
        ["Mother", student[17]],
        ["Parent Phone", student[18]]

    ]

    table = Table(data, colWidths=[150,300])

    table.setStyle(TableStyle([

        ("GRID",(0,0),(-1,-1),1,colors.black),
        ("BACKGROUND",(0,0),(0,-1),colors.lightgrey),
        ("BOTTOMPADDING",(0,0),(-1,-1),8)

    ]))

    elements.append(table)

    elements.append(Spacer(1,20))

    # -----------------------------
    # Professional
    # -----------------------------

    elements.append(
        Paragraph("<b>Professional Profiles</b>", heading)
    )

    data = [

        ["GitHub", student[19] if student[19] else "-"],
        ["LinkedIn", student[20] if student[20] else "-"]

    ]

    table = Table(data, colWidths=[150,300])

    table.setStyle(TableStyle([

        ("GRID",(0,0),(-1,-1),1,colors.black),
        ("BACKGROUND",(0,0),(0,-1),colors.lightgrey),
        ("BOTTOMPADDING",(0,0),(-1,-1),8)

    ]))

    elements.append(table)

    doc.build(elements)

    buffer.seek(0)

    response = make_response(buffer.read())

    response.headers["Content-Type"] = "application/pdf"

    response.headers["Content-Disposition"] = \
        f"attachment; filename={student[2]}_Profile.pdf"

    return response

# -----------------------------------
# Delete Student
# -----------------------------------
@app.route("/delete-student/<int:id>")
def delete_student(id):

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM students WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/students")

# -----------------------------------
# About
# -----------------------------------
@app.route("/about")
def about():
    return render_template("about.html")


# -----------------------------------
# Contact
# -----------------------------------
@app.route("/contact")
def contact():
    return render_template("contact.html")


# -----------------------------------
# Run Application
# -----------------------------------
if __name__ == "__main__":
    app.run(debug=True)