from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
import csv
import io

app = Flask(__name__)
app.secret_key = "student_prediction_system_2026"

# --- Database Connection ---
def get_db_connection():
    try:
        return mysql.connector.connect(
            host="localhost", 
            user="root", 
            password="", 
            database="student1"
        )
    except mysql.connector.Error:
        return None

@app.route('/')
def index():
    return redirect(url_for('login'))

# Mixed Login Page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        uname = request.form.get('username')
        pwd = request.form.get('password')
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username=%s", (uname,))
            user = cursor.fetchone()
            conn.close()
            if user and user['password'] == pwd:
                session['role'], session['name'] = 'teacher', user['name']
                return redirect(url_for('teacher_dashboard'))
        flash("Invalid Teacher Credentials!")
    return render_template('login.html')

# STUDENT PORTAL LOGIN (For Students)
@app.route('/student_login', methods=['POST'])
def student_login():
    s_name = request.form.get('name')
    s_dob = request.form.get('dob')
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        query = "SELECT * FROM students_dashboard WHERE name=%s AND dob=%s"
        cursor.execute(query, (s_name, s_dob))
        student_data = cursor.fetchone()
        conn.close()
        if student_data:
            return render_template('student_lookup.html', student=student_data)
        else:
            flash("Student record not found! Check Name and DOB.")
            return redirect(url_for('login'))
    return redirect(url_for('login'))

# TEACHER DASHBOARD
@app.route('/teacher/dashboard')
def teacher_dashboard():
    if session.get('role') != 'teacher': return redirect(url_for('login'))
    conn = get_db_connection()
    if not conn: return "DB Error"
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT COUNT(*) as total FROM students_dashboard")
    total_data = cursor.fetchone()
    total = total_data['total'] if total_data else 0
    
    if total > 0:
        cursor.execute("SELECT AVG(attendance_percent) as avg_att FROM students_dashboard")
        att = cursor.fetchone()['avg_att'] or 0
        cursor.execute("SELECT COUNT(*) as count FROM students_dashboard WHERE overall_avg >= 60")
        passed = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM students_dashboard WHERE overall_avg >= 33 AND overall_avg < 60")
        risk = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM students_dashboard WHERE overall_avg < 33")
        failed = cursor.fetchone()['count']
        
        stats = {
            'total': total, 'avg_att': round(att, 1), 
            'pass_rate': round(((passed+risk)/total*100), 1),
            'passed': passed, 'risk': risk, 'failed': failed
        }
    else:
        stats = {'total': 0, 'avg_att': 0, 'pass_rate': 0, 'passed': 0, 'risk': 0, 'failed': 0}

    cursor.execute("SELECT * FROM students_dashboard ORDER BY overall_avg DESC LIMIT 10")
    students = cursor.fetchall()
    conn.close()
    return render_template('teacher_dash.html', stats=stats, students=students)

# REPORTS VIEW (Fixing 404)
@app.route('/teacher/reports')
def reports():
    if session.get('role') != 'teacher': return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM students_dashboard ORDER BY overall_avg DESC")
    students = cursor.fetchall()
    conn.close()
    return render_template('reports.html', students=students)

# STUDENT VIEW/LOOKUP
@app.route('/teacher/student_view', methods=['GET', 'POST'])
def student_view_lookup():
    if session.get('role') != 'teacher': return redirect(url_for('login'))
    
    student_data = None
    if request.method == 'POST':
        # Change 'username' to 'roll_no' to match your goal
        s_roll = request.form.get('roll_no') 
        s_dob = request.form.get('dob')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            # Query by roll_no instead of name
            cursor.execute("SELECT * FROM students_dashboard WHERE roll_no=%s AND dob=%s", (s_roll, s_dob))
            student_data = cursor.fetchone()
            conn.close()
            
            if not student_data:
                flash("Student record not found! Please check Roll No and DOB.")
                
    return render_template('student_lookup.html', student=student_data)

# ADD NEW STUDENT (Fixing 404)
from flask import Flask, render_template, request, redirect, url_for, session, flash
# Assuming you already have get_db_connection set up

# Route 1: Step 1 - Basic Student Details
@app.route('/teacher/add_student/step1', methods=['GET', 'POST'])
def add_student_step1():
    # If session is empty, initialize it as a dictionary
    if 'student_reg_data' not in session:
        session['student_reg_data'] = {}

    if request.method == 'POST':
        # 1. Capture data from Step 1 form
        # We fetch current session data, update it, and re-assign it. 
        # Directly updating session['student_reg_data']['name'] often doesn't save correctly.
        s_data = session['student_reg_data']
        s_data['roll_no'] = request.form.get('roll_no')
        s_data['name'] = request.form.get('name')
        s_data['dob'] = request.form.get('dob') # Format will be YYYY-MM-DD from flatpickr
        s_data['attendance'] = request.form.get('attendance')
        s_data['overall_avg'] = request.form.get('overall_avg')
        
        # 2. Save back to session and mark as modified
        session['student_reg_data'] = s_data
        session.modified = True
        
        # 3. Redirect to Step 2
        return redirect(url_for('add_student_step2'))

    # GET Request: Fetch existing data from session to pre-fill form if user clicked 'Back'
    existing_data = session.get('student_reg_data', {})
    return render_template('add_student_step1.html', data=existing_data)


# Route 2: Step 2 - More Details (Gender, Dept, Subjects)
@app.route('/teacher/add_student/step2', methods=['GET', 'POST'])
def add_student_step2():
    if 'student_reg_data' not in session:
        return redirect(url_for('add_student_step1'))

    if request.method == 'POST':
        action = request.form.get('action')
        s_data = session['student_reg_data']
        
        # HTML 'name' attribute se data capture kar rahe hain
        s_data['gender'] = request.form.get('gender', 'Other')
        s_data['department'] = request.form.get('department', '')
        s_data['parental_education'] = request.form.get('parental_education', '')
        
        # Subjects data (Aapke HTML inputs ke mutabiq)
        s_data['subject_1_name'] = request.form.get('subject_1_name', 'N/A')
        s_data['score_1'] = request.form.get('score_1') or 0
        s_data['subject_2_name'] = request.form.get('subject_2_name', 'N/A')
        s_data['score_2'] = request.form.get('score_2') or 0

        session['student_reg_data'] = s_data
        session.modified = True 

        if action == 'Back':
            return redirect(url_for('add_student_step1'))
        return redirect(url_for('add_student_preview'))

    return render_template('add_student_step2.html', data=session.get('student_reg_data'))

# Route 3: Step 3 - Final Preview and Database Insert
@app.route('/teacher/add_student/preview', methods=['GET', 'POST'])
def add_student_preview():
    all_data = session.get('student_reg_data')
    if not all_data:
        return redirect(url_for('add_student_step1'))

    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'Edit':
            return redirect(url_for('add_student_step2'))
            
        elif action == 'Final Submit':
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    # Query matches image_46981d.png (12 columns)
                    query = """INSERT INTO students_dashboard 
                               (roll_no, name, dob, gender, department, parental_education, 
                                attendance_percent, overall_avg, subject_1_name, score_1, 
                                subject_2_name, score_2) 
                               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
                    
                    values = (
                        all_data.get('roll_no'),
                        all_data.get('name'),
                        all_data.get('dob'),
                        all_data.get('gender'),
                        all_data.get('department'),
                        all_data.get('parental_education'),
                        all_data.get('attendance'),
                        all_data.get('overall_avg'),
                        all_data.get('subject_1_name'),
                        all_data.get('score_1'),
                        all_data.get('subject_2_name'),
                        all_data.get('score_2')
                    )
                    
                    cursor.execute(query, values)
                    conn.commit()
                    session.pop('student_reg_data', None) # Clear session after save
                    flash("Data Saved Successfully!")
                    return redirect(url_for('teacher_dashboard'))
                except Exception as e:
                    print("SQL ERROR:", e) # Terminal mein error check karein
                    flash(f"Error: {e}")
                finally:
                    conn.close()
                    
    return render_template('add_student_preview.html', data=all_data)


@app.route('/teacher/delete_student/<int:roll_no>')
@app.route('/delete_student/<int:roll_no>')
def delete_student(roll_no):
    if session.get('role') != 'teacher': 
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True) # dictionary=True taaki name asani se nikal sake
        
        # 1. Pehle student ka naam nikaalein delete karne se pehle
        cursor.execute("SELECT name FROM students_dashboard WHERE roll_no = %s", (roll_no,))
        student = cursor.fetchone()
        
        if student:
            student_name = student['name']
            
            # 2. Ab delete karne 
            cursor.execute("DELETE FROM students_dashboard WHERE roll_no = %s", (roll_no,))
            conn.commit()
            
            # 3. Name ke saath flash message bhejein
            flash(f"{student_name} (Roll No: {roll_no}) deleted successfully!")
        else:
            flash(f"Student with Roll No {roll_no} not found.")
            
        conn.close()
    
    return redirect(url_for('reports'))

@app.route('/teacher/edit_student/<int:roll_no>', methods=['GET', 'POST'])
def edit_student(roll_no):
    if session.get('role') != 'teacher': return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        # Get data from the form
        new_name = request.form.get('name')
        new_att = request.form.get('attendance')
        new_avg = request.form.get('overall_avg')
        
        # Update Query
        query = """UPDATE students_dashboard 
                   SET name=%s, attendance_percent=%s, overall_avg=%s 
                   WHERE roll_no=%s"""
        cursor.execute(query, (new_name, new_att, new_avg, roll_no))
        conn.commit()
        conn.close()
        
        flash(f"{new_name} (Roll Number: {roll_no}) updated successfully!")
        return redirect(url_for('reports')) # Redirect back to reports

    # GET: Load current data to pre-fill the form
    cursor.execute("SELECT * FROM students_dashboard WHERE roll_no=%s", (roll_no,))
    student = cursor.fetchone()
    conn.close()
    
    return render_template('edit_student.html', student=student)

# EXPORT DATA (Fixing 404)
@app.route('/teacher/export_csv')
def export_csv():
    if session.get('role') != 'teacher': return redirect(url_for('login'))
    conn = get_db_connection()
    if not conn: return "DB Error"
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT name, attendance_percent, overall_avg FROM students_dashboard")
    rows = cursor.fetchall()
    dest = io.StringIO()
    writer = csv.writer(dest)
    if rows:
        writer.writerow(rows[0].keys())
        for r in rows: writer.writerow(r.values())
    conn.close()
    return Response(dest.getvalue(), mimetype="text/csv", headers={"Content-disposition":"attachment; filename=report.csv"})

# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)