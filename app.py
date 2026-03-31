from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from functools import wraps
import sqlite3
import hashlib
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'medapp_secret_key_2024'

@app.route('/sitemap.xml')
def sitemap():
    return send_from_directory('.', 'sitemap.xml')


@app.route('/robots.txt')
def robots():
    return send_from_directory('.', 'robots.txt')
DB_PATH = 'medapp.db'

# ─── DATABASE ───────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript('''
        CREATE TABLE IF NOT EXISTS User (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS Category (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            discription TEXT
        );

        CREATE TABLE IF NOT EXISTS DoctorProfile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            description TEXT,
            category_id INTEGER,
            phone_number TEXT,
            bio TEXT,
            experience_year INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES User(id),
            FOREIGN KEY (category_id) REFERENCES Category(id)
        );

        CREATE TABLE IF NOT EXISTS WorkSchedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL,
            day_of_week TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            FOREIGN KEY (doctor_id) REFERENCES DoctorProfile(id)
        );

        CREATE TABLE IF NOT EXISTS Appointment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            time TIMESTAMP NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (doctor_id) REFERENCES DoctorProfile(id),
            FOREIGN KEY (user_id) REFERENCES User(id)
        );

        CREATE TABLE IF NOT EXISTS Chat (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            Appointment_id INTEGER,
            creat_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES User(id),
            FOREIGN KEY (doctor_id) REFERENCES DoctorProfile(id)
        );

        CREATE TABLE IF NOT EXISTS message (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            sender_id INTEGER NOT NULL,
            message_id TEXT,
            FOREIGN KEY (chat_id) REFERENCES Chat(id)
        );
    ''')

    # Seed admin
    admin_pw = hashlib.sha256('admin123'.encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO User (full_name, email, password_hash, role) VALUES (?,?,?,?)",
              ('Admin User', 'admin@medapp.uz', admin_pw, 'admin'))

    # Seed categories
    cats = [('Kardiologiya','Yurak kasalliklari'),('Nevrologiya','Asab tizimi'),
            ('Pediatriya','Bolalar shifokori'),('Terapiya','Umumiy terapiya'),
            ('Ortopediya','Tayanch-harakat tizimi')]
    for cat in cats:
        c.execute("INSERT OR IGNORE INTO Category (name, discription) VALUES (?,?)", cat)

    # Seed doctor user
    doc_pw = hashlib.sha256('doctor123'.encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO User (full_name, email, password_hash, role) VALUES (?,?,?,?)",
              ('Dr. Alisher Karimov', 'doctor@medapp.uz', doc_pw, 'doctor'))
    c.execute("SELECT id FROM User WHERE email='doctor@medapp.uz'")
    doc_user = c.fetchone()
    if doc_user:
        c.execute("INSERT OR IGNORE INTO DoctorProfile (user_id, full_name, description, category_id, phone_number, bio, experience_year) VALUES (?,?,?,?,?,?,?)",
                  (doc_user['id'], 'Dr. Alisher Karimov', 'Yurak kasalliklari mutaxassisi', 1, '+998901234567',
                   '15 yillik tajribaga ega kardiolog. Moskva tibbiyot universitetini tamomlagan.', 15))

    conn.commit()
    conn.close()

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

# ─── AUTH DECORATORS ─────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Iltimos avval tizimga kiring', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('role') not in roles:
                flash('Sizda bu sahifaga ruxsat yo\'q', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated
    return decorator

# ─── AUTH ROUTES ─────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET','POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form.get('email','').strip()
        password = request.form.get('password','')
        db = get_db()
        user = db.execute("SELECT * FROM User WHERE email=? AND password_hash=?",
                          (email, hash_pw(password))).fetchone()
        db.close()
        if user:
            session['user_id'] = user['id']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            session['email'] = user['email']
            flash(f'Xush kelibsiz, {user["full_name"]}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Email yoki parol noto\'g\'ri', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        full_name = request.form.get('full_name','').strip()
        email = request.form.get('email','').strip()
        password = request.form.get('password','')
        confirm = request.form.get('confirm_password','')
        if password != confirm:
            flash('Parollar mos kelmadi', 'danger')
            return render_template('register.html')
        if len(password) < 6:
            flash('Parol kamida 6 ta belgidan iborat bo\'lishi kerak', 'danger')
            return render_template('register.html')
        db = get_db()
        existing = db.execute("SELECT id FROM User WHERE email=?", (email,)).fetchone()
        if existing:
            db.close()
            flash('Bu email allaqachon ro\'yxatdan o\'tgan', 'danger')
            return render_template('register.html')
        db.execute("INSERT INTO User (full_name, email, password_hash, role) VALUES (?,?,?,?)",
                   (full_name, email, hash_pw(password), 'user'))
        db.commit()
        db.close()
        flash('Muvaffaqiyatli ro\'yxatdan o\'tdingiz! Endi kirish mumkin.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Tizimdan chiqildi', 'info')
    return redirect(url_for('login'))

# ─── DASHBOARD ───────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    role = session.get('role')
    stats = {}

    if role == 'admin':
        stats['users'] = db.execute("SELECT COUNT(*) as c FROM User WHERE role='user'").fetchone()['c']
        stats['doctors'] = db.execute("SELECT COUNT(*) as c FROM DoctorProfile").fetchone()['c']
        stats['appointments'] = db.execute("SELECT COUNT(*) as c FROM Appointment").fetchone()['c']
        stats['categories'] = db.execute("SELECT COUNT(*) as c FROM Category").fetchone()['c']
        recent_appointments = db.execute("""
            SELECT a.*, u.full_name as patient_name, dp.full_name as doctor_name
            FROM Appointment a
            JOIN User u ON a.user_id = u.id
            JOIN DoctorProfile dp ON a.doctor_id = dp.id
            ORDER BY a.created_at DESC LIMIT 5
        """).fetchall()
        db.close()
        return render_template('admin/dashboard.html', stats=stats, recent_appointments=recent_appointments)

    elif role == 'doctor':
        dp = db.execute("SELECT * FROM DoctorProfile WHERE user_id=?", (session['user_id'],)).fetchone()
        if dp:
            stats['appointments'] = db.execute("SELECT COUNT(*) as c FROM Appointment WHERE doctor_id=?", (dp['id'],)).fetchone()['c']
            stats['pending'] = db.execute("SELECT COUNT(*) as c FROM Appointment WHERE doctor_id=? AND status='pending'", (dp['id'],)).fetchone()['c']
            upcoming = db.execute("""
                SELECT a.*, u.full_name as patient_name
                FROM Appointment a JOIN User u ON a.user_id=u.id
                WHERE a.doctor_id=? ORDER BY a.time DESC LIMIT 5
            """, (dp['id'],)).fetchall()
        else:
            upcoming = []
        db.close()
        return render_template('doctor/dashboard.html', stats=stats, upcoming=upcoming, dp=dp)

    else:  # user
        appointments = db.execute("""
            SELECT a.*, dp.full_name as doctor_name, c.name as category
            FROM Appointment a
            JOIN DoctorProfile dp ON a.doctor_id=dp.id
            LEFT JOIN Category c ON dp.category_id=c.id
            WHERE a.user_id=? ORDER BY a.time DESC LIMIT 5
        """, (session['user_id'],)).fetchall()
        doctors_count = db.execute("SELECT COUNT(*) as c FROM DoctorProfile").fetchone()['c']
        db.close()
        return render_template('user/dashboard.html', appointments=appointments, doctors_count=doctors_count)

# ─── DOCTORS ─────────────────────────────────────────────────────────────────

@app.route('/doctors')
@login_required
def doctors():
    db = get_db()
    doctors = db.execute("""
        SELECT dp.*, c.name as category_name, u.email
        FROM DoctorProfile dp
        LEFT JOIN Category c ON dp.category_id=c.id
        JOIN User u ON dp.user_id=u.id
    """).fetchall()
    categories = db.execute("SELECT * FROM Category").fetchall()
    db.close()
    return render_template('doctors.html', doctors=doctors, categories=categories)

@app.route('/doctors/<int:doctor_id>')
@login_required
def doctor_detail(doctor_id):
    db = get_db()
    doctor = db.execute("""
        SELECT dp.*, c.name as category_name, u.email
        FROM DoctorProfile dp
        LEFT JOIN Category c ON dp.category_id=c.id
        JOIN User u ON dp.user_id=u.id
        WHERE dp.id=?
    """, (doctor_id,)).fetchone()
    schedules = db.execute("SELECT * FROM WorkSchedule WHERE doctor_id=? AND is_active=1", (doctor_id,)).fetchall()
    db.close()
    if not doctor:
        flash('Shifokor topilmadi', 'danger')
        return redirect(url_for('doctors'))
    return render_template('doctor_detail.html', doctor=doctor, schedules=schedules)

# ─── APPOINTMENTS ─────────────────────────────────────────────────────────────

@app.route('/appointments')
@login_required
def appointments():
    db = get_db()
    role = session.get('role')
    if role == 'admin':
        appts = db.execute("""
            SELECT a.*, u.full_name as patient_name, dp.full_name as doctor_name
            FROM Appointment a
            JOIN User u ON a.user_id=u.id
            JOIN DoctorProfile dp ON a.doctor_id=dp.id
            ORDER BY a.time DESC
        """).fetchall()
    elif role == 'doctor':
        dp = db.execute("SELECT * FROM DoctorProfile WHERE user_id=?", (session['user_id'],)).fetchone()
        appts = db.execute("""
            SELECT a.*, u.full_name as patient_name
            FROM Appointment a JOIN User u ON a.user_id=u.id
            WHERE a.doctor_id=? ORDER BY a.time DESC
        """, (dp['id'],)).fetchall() if dp else []
    else:
        appts = db.execute("""
            SELECT a.*, dp.full_name as doctor_name, c.name as category
            FROM Appointment a
            JOIN DoctorProfile dp ON a.doctor_id=dp.id
            LEFT JOIN Category c ON dp.category_id=c.id
            WHERE a.user_id=? ORDER BY a.time DESC
        """, (session['user_id'],)).fetchall()
    db.close()
    return render_template('appointments.html', appointments=appts)

@app.route('/appointments/book/<int:doctor_id>', methods=['GET','POST'])
@login_required
@role_required('user')
def book_appointment(doctor_id):
    db = get_db()
    doctor = db.execute("""
        SELECT dp.*, c.name as category_name FROM DoctorProfile dp
        LEFT JOIN Category c ON dp.category_id=c.id WHERE dp.id=?
    """, (doctor_id,)).fetchone()
    schedules = db.execute("SELECT * FROM WorkSchedule WHERE doctor_id=? AND is_active=1", (doctor_id,)).fetchall()
    if request.method == 'POST':
        appt_time = request.form.get('appointment_time')
        db.execute("INSERT INTO Appointment (doctor_id, user_id, status, time) VALUES (?,?,?,?)",
                   (doctor_id, session['user_id'], 'pending', appt_time))
        db.commit()
        db.close()
        flash('Uchrashув muvaffaqiyatli band qilindi!', 'success')
        return redirect(url_for('appointments'))
    db.close()
    return render_template('book_appointment.html', doctor=doctor, schedules=schedules)

@app.route('/appointments/<int:appt_id>/update', methods=['POST'])
@login_required
def update_appointment(appt_id):
    status = request.form.get('status')
    db = get_db()
    db.execute("UPDATE Appointment SET status=? WHERE id=?", (status, appt_id))
    db.commit()
    db.close()
    flash('Status yangilandi', 'success')
    return redirect(url_for('appointments'))

# ─── ADMIN ROUTES ─────────────────────────────────────────────────────────────

@app.route('/admin/users')
@login_required
@role_required('admin')
def admin_users():
    db = get_db()
    users = db.execute("SELECT * FROM User ORDER BY created_at DESC").fetchall()
    db.close()
    return render_template('admin/users.html', users=users)

@app.route('/admin/doctors/add', methods=['GET','POST'])
@login_required
@role_required('admin')
def admin_add_doctor():
    db = get_db()
    categories = db.execute("SELECT * FROM Category").fetchall()
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        password = request.form.get('password','doctor123')
        category_id = request.form.get('category_id')
        phone_number = request.form.get('phone_number')
        bio = request.form.get('bio')
        experience_year = request.form.get('experience_year')
        description = request.form.get('description')

        existing = db.execute("SELECT id FROM User WHERE email=?", (email,)).fetchone()
        if existing:
            flash('Bu email allaqachon mavjud', 'danger')
        else:
            db.execute("INSERT INTO User (full_name, email, password_hash, role) VALUES (?,?,?,?)",
                       (full_name, email, hash_pw(password), 'doctor'))
            user = db.execute("SELECT id FROM User WHERE email=?", (email,)).fetchone()
            db.execute("INSERT INTO DoctorProfile (user_id, full_name, description, category_id, phone_number, bio, experience_year) VALUES (?,?,?,?,?,?,?)",
                       (user['id'], full_name, description, category_id, phone_number, bio, experience_year))
            db.commit()
            flash('Shifokor muvaffaqiyatli qo\'shildi!', 'success')
            db.close()
            return redirect(url_for('doctors'))
    db.close()
    return render_template('admin/add_doctor.html', categories=categories)

@app.route('/admin/categories')
@login_required
@role_required('admin')
def admin_categories():
    db = get_db()
    cats = db.execute("SELECT c.*, COUNT(dp.id) as doctor_count FROM Category c LEFT JOIN DoctorProfile dp ON c.id=dp.category_id GROUP BY c.id").fetchall()
    db.close()
    return render_template('admin/categories.html', categories=cats)

@app.route('/admin/categories/add', methods=['POST'])
@login_required
@role_required('admin')
def admin_add_category():
    name = request.form.get('name')
    desc = request.form.get('discription')
    db = get_db()
    db.execute("INSERT INTO Category (name, discription) VALUES (?,?)", (name, desc))
    db.commit()
    db.close()
    flash('Kategoriya qo\'shildi', 'success')
    return redirect(url_for('admin_categories'))

# ─── PROFILE ─────────────────────────────────────────────────────────────────

@app.route('/profile')
@login_required
def profile():
    db = get_db()
    user = db.execute("SELECT * FROM User WHERE id=?", (session['user_id'],)).fetchone()
    dp = None
    schedules = []
    if session.get('role') == 'doctor':
        dp = db.execute("SELECT dp.*, c.name as category_name FROM DoctorProfile dp LEFT JOIN Category c ON dp.category_id=c.id WHERE dp.user_id=?", (session['user_id'],)).fetchone()
        if dp:
            schedules = db.execute("SELECT * FROM WorkSchedule WHERE doctor_id=?", (dp['id'],)).fetchall()
    db.close()
    return render_template('profile.html', user=user, dp=dp, schedules=schedules)

if __name__ == '__main__':
    if not os.path.exists(DB_PATH):
        init_db()
    else:
        init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
