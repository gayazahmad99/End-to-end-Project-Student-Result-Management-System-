from flask import Flask, render_template, request, redirect, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import MySQLdb.cursors



app = Flask(__name__)
app.secret_key = "secret123"


# DB CONFIG
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'root123'
app.config['MYSQL_DB'] = 'student_result_system'

mysql = MySQL(app)

# ================= LOGIN =================
@app.route('/', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        cur = mysql.connection.cursor()
        cur.execute("SELECT password FROM users WHERE email=%s",(email,))
        user = cur.fetchone()

        print("DB Password:", user)

        if user and check_password_hash(user[0], password):
            session['user'] = email
            flash("Login Successful ✅", "success")
            return redirect('/dashboard')
        else:
            flash("Invalid Email or Password ❌", "danger")

    return render_template('login.html')

# ================= REGISTER =================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        contact = request.form.get('contact')
        email = request.form.get('email')
        security_question = request.form.get('security_question')
        answer = request.form.get('answer')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        terms = request.form.get('terms')

        if not first_name or not last_name or not contact or not email or not password or not confirm_password:
            flash("All fields required ❌", "danger")
            return redirect('/register')

        if password != confirm_password:
            flash("Passwords do not match ❌", "danger")
            return redirect('/register')

        if not terms:
            flash("Please accept Terms & Conditions ❌", "danger")
            return redirect('/register')

        cur = mysql.connection.cursor()

        # ✅ EMAIL CHECK (FIXED)
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        existing_user = cur.fetchone()

        if existing_user:
            flash("Email already exists ❌", "danger")
            return redirect('/register')

        # 🔐 HASH PASSWORD
        hashed = generate_password_hash(password)

        # 💾 INSERT
        cur.execute("""
            INSERT INTO users(first_name, last_name, contact, email, security_question, answer, password)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (first_name, last_name, contact, email, security_question, answer, hashed))

        mysql.connection.commit()

        flash("Registration Successful 🎉", "success")
        return redirect('/')

    return render_template('register.html')


# ================= FORGET =================
@app.route('/forget', methods=['GET','POST'])
def forget():
    if request.method == 'POST':
        data = request.form

        if not data['email'] or not data['answer'] or not data['new_password']:
            flash("All fields required ❌", "danger")
            return redirect('/forget')

        hashed = generate_password_hash(data['new_password'])

        cur = mysql.connection.cursor()

        # ✅ UPDATED LINE (security_question add kiya)
        cur.execute("""
            SELECT * FROM users 
            WHERE email=%s AND answer=%s
        """, (data['email'], data['answer']))

        user = cur.fetchone()

        if user:
            cur.execute("""
                UPDATE users SET password=%s WHERE email=%s
            """, (hashed, data['email']))

            mysql.connection.commit()

            flash("Password Updated 🔐", "success")
            return redirect('/')
        else:
            flash("Wrong Answer ❌", "danger")

    return render_template('forget.html')


# ================= DASHBOARD =================
@app.route('/dashboard')
def dashboard():
    cur = mysql.connection.cursor()

    # Total Students
    cur.execute("SELECT COUNT(*) FROM students")
    total_students = cur.fetchone()[0]

    # Total Courses
    cur.execute("SELECT COUNT(*) FROM courses")
    total_courses = cur.fetchone()[0]

    # Total Results
    cur.execute("SELECT COUNT(*) FROM results")
    total_results = cur.fetchone()[0]

    cur.close()

    return render_template(
        'dashboard.html',
        total_students=total_students,
        total_courses=total_courses,
        total_results=total_results
    )


# ================= COURSE =================
@app.route('/course', methods=['GET', 'POST'])
def course():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    search_query = request.args.get('search')

    if request.method == 'POST':
        name = request.form.get('name')
        duration = request.form.get('duration')
        charges = request.form.get('charges')
        description = request.form.get('description')
        course_id = request.form.get('id')

        # ✅ Validation
        if not name:
            flash("Course name required ❌", "danger")
            return redirect('/course')

        try:
            # ✅ UPDATE (same logic)
            if course_id and course_id.isdigit():
                cur.execute("""
                    UPDATE courses 
                    SET name=%s, duration=%s, charges=%s, description=%s 
                    WHERE id=%s
                """, (name, duration, charges, description, course_id))

                flash("Course Updated ✏️", "info")

            # ✅ INSERT (same logic)
            else:
                cur.execute("""
                    INSERT INTO courses(name, duration, charges, description)
                    VALUES(%s, %s, %s, %s)
                """, (name, duration, charges, description))

                flash("Course Added 📚", "success")

            mysql.connection.commit()

        except Exception as e:
            mysql.connection.rollback()
            flash(f"Error: {str(e)}", "danger")

        return redirect('/course')

    # ✅ SEARCH (same logic)
    if search_query:
        cur.execute("""
            SELECT * FROM courses 
            WHERE name LIKE %s
        """, ('%' + search_query + '%',))
    else:
        cur.execute("SELECT * FROM courses")

    data = cur.fetchall() or []
    cur.close()

    return render_template('course.html', courses=data)


# ✅ DELETE (same route)
@app.route('/delete_course/<int:id>', methods=['POST'])
def delete_course(id):
    cur = mysql.connection.cursor()

    try:
        cur.execute("DELETE FROM courses WHERE id=%s", (id,))
        mysql.connection.commit()
        flash("Course Deleted 🗑️", "danger")

    except Exception as e:
        mysql.connection.rollback()
        flash(f"Error: {str(e)}", "danger")

    cur.close()
    return redirect('/course')

# ================= STUDENT =================
@app.route('/student', methods=['GET','POST'])
def student():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)

    # ================== INSERT ==================
    if request.method == 'POST':
        data = request.form

        if not data.get('roll_no') or not data.get('name'):
            flash("Required fields missing ❌", "danger")
            return redirect('/student')

        if not data.get('gender'):
            flash("Select gender ❌", "danger")
            return redirect('/student')

        if not data.get('course_id'):
            flash("Select course ❌", "danger")
            return redirect('/student')

        try:
            cur.execute("""
            INSERT INTO students
            (roll_no, name, email, gender, dob, contact, course_id, state, city, pin, address, admission_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (data.get('roll_no'), data.get('name'), data.get('email'),
             data.get('gender'), data.get('dob'), data.get('contact'),
             data.get('course_id'), data.get('state'), data.get('city'),
             data.get('pin'), data.get('address'), data.get('admission_date')))

            mysql.connection.commit()
            flash("Student Added 👨‍🎓", "success")

        except Exception as e:
            mysql.connection.rollback()

            if "Duplicate entry" in str(e):
                flash("❌ Roll No already exists!", "danger")
            else:
                flash("❌ Something went wrong!", "danger")

        return redirect('/student')

    # ================== LOAD COURSES ==================
    cur.execute("SELECT id,name FROM courses")
    courses = cur.fetchall()

    # ================== 🔍 SEARCH ==================
    search = request.args.get('search')

    if search:
        cur.execute("""
        SELECT students.*, courses.name AS course_name
        FROM students
        LEFT JOIN courses ON students.course_id = courses.id
        WHERE students.roll_no LIKE %s
        """, (f"%{search}%",))
    else:
        cur.execute("""
        SELECT students.*, courses.name AS course_name
        FROM students
        LEFT JOIN courses ON students.course_id = courses.id
        """)

    students = cur.fetchall()

    return render_template('student.html', students=students, courses=courses)

# ================= UPDATE STUDENT =================
@app.route('/update_student/<int:id>', methods=['POST'])
def update_student(id):
    cur = mysql.connection.cursor()

    cur.execute("""
    UPDATE students SET 
    roll_no=%s,
    name=%s,
    email=%s,
    gender=%s,
    dob=%s,
    contact=%s,
    course_id=%s,
    state=%s,
    city=%s,
    pin=%s,
    address=%s,
    admission_date=%s
    WHERE id=%s
    """,
    (request.form.get('roll_no'), request.form.get('name'), request.form.get('email'),
     request.form.get('gender'), request.form.get('dob'), request.form.get('contact'),
     request.form.get('course_id'), request.form.get('state'), request.form.get('city'),
     request.form.get('pin'), request.form.get('address'),
     request.form.get('admission_date'), id))

    mysql.connection.commit()

    flash("Student Updated ✏️", "info")
    return redirect('/student')


# ================= DELETE STUDENT =================
@app.route('/delete_student/<int:id>')
def delete_student(id):
    cur = mysql.connection.cursor()

    cur.execute("DELETE FROM students WHERE id=%s", (id,))
    mysql.connection.commit()

    flash("Student Deleted 🗑", "info")
    return redirect('/student')


# ================= RESULT =================
@app.route('/result', methods=['GET','POST'])
def result():
    cur = mysql.connection.cursor()

    if request.method == 'POST':

        # ✅ SAFE GET (no crash)
        student_id = request.form.get('student_id')
        obtained = request.form.get('obtained_marks')
        total = request.form.get('total_marks')

        # ✅ VALIDATION
        if not student_id or not obtained or not total:
            flash("All fields required ❌", "danger")
            return redirect('/result')

        obtained = int(obtained)
        total = int(total)

        # ✅ avoid divide by zero
        if total == 0:
            flash("Total marks cannot be 0 ❌", "danger")
            return redirect('/result')

        percentage = (obtained / total) * 100

        # ✅ GET student name + course
        cur.execute("""
        SELECT students.id, students.roll_no, students.name, courses.name
        FROM students
        LEFT JOIN courses ON students.course_id = courses.id
        WHERE students.id=%s
        """, (student_id,))

        data = cur.fetchone()


        # ✅ SAFETY FIX
        if not data:
            flash("Student not found ❌", "danger")
            return redirect('/result')

        name = data[0]
        course = data[1]

        # ✅ INSERT
        cur.execute("""
        INSERT INTO results(student_id,name,course,obtained_marks,total_marks,percentage)
        VALUES(%s,%s,%s,%s,%s,%s)
        """, (student_id, name, course, obtained, total, percentage))

        mysql.connection.commit()

        flash("Result Saved 📊", "success")
        return redirect('/result')

    # ✅ LOAD STUDENTS
    cur.execute("""
                SELECT students.id, students.roll_no, students.name, courses.name
                FROM students
                         LEFT JOIN courses ON students.course_id = courses.id
                """)
    students = cur.fetchall()
    print("student", students)
    return render_template('result.html', students=students)


# 🔥 SAME FUNCTION (no change needed)
@app.route('/get_student/<int:student_id>')
def get_student(student_id):
    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT students.name, courses.name 
        FROM students
        LEFT JOIN courses ON students.course_id = courses.id
        WHERE students.id = %s
    """, (student_id,))

    data = cur.fetchone()

    if data:
        return {
            "name": data[0],
            "course": data[1]
        }
    else:
        return {}


# ================= VIEW RESULT (SEARCH) =================
# ================= VIEW RESULT =================
@app.route('/view_result', methods=['GET','POST'])
def view_result():
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        roll = request.form['roll']

        cur.execute("""
        SELECT students.roll_no, students.name, courses.name,
               results.obtained_marks, results.total_marks, results.percentage
        FROM results
        JOIN students ON results.student_id = students.id
        LEFT JOIN courses ON students.course_id = courses.id
        WHERE students.roll_no=%s
        """,(roll,))
    else:
        cur.execute("""
        SELECT students.roll_no, students.name, courses.name,
               results.obtained_marks, results.total_marks, results.percentage
        FROM results
        JOIN students ON results.student_id = students.id
        LEFT JOIN courses ON students.course_id = courses.id
        """)

    data = cur.fetchall()
    return render_template('view_result.html', results=data)

# ================= LOGOUT =================
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged Out 👋", "info")
    return redirect('/')


# ================= EXIT =================
@app.route('/exit')
def exit_app():
    flash("Application Closed ❌", "info")
    return redirect('/')


if __name__ == "__main__":
    app.run(debug=True)