from datetime import date, datetime
from functools import wraps
import hashlib
import os
import sqlite3

from flask import Flask, Response, flash, redirect, render_template, request, send_from_directory, session, url_for

app = Flask(__name__)
app.secret_key = 'medapp_secret_key_2024'

DB_PATH = 'medapp.db'
SITE_URL = 'https://doccom.pythonanywhere.com'
SITE_NAME = 'doccom'
SITE_AUTHOR = 'Abdulbosit Shuhratov'
DEFAULT_OG_IMAGE = f'{SITE_URL}/static/og-image.svg'
GOOGLE_VERIFICATION = os.environ.get('GOOGLE_SITE_VERIFICATION', 'googlea59ec7f736971362')
SITE_KEYWORDS = [
    'doctor appointment uzbekistan',
    'online doctor booking uz',
    'tibbiy yozilish sayti',
    'doccom uz',
    'Abdulbosit Shuhratov project',
    'clinic booking system',
    'doctor booking platform',
    'shifokor qabuli online',
    'doktor qabuliga yozilish',
    'online navbat olish',
    'hospital appointment system',
    'medical booking website',
    'uzbekistan doctors online',
    'best doctor booking app uz',
    'tezkor shifokor qidiruvi',
    'private clinic appointment',
    'family doctor booking',
    'doctor search uzbekistan',
    'book a doctor online',
    'medical appointment booking',
    'appointment booking system flask',
    'healthcare web app uz',
    'doktorlar royxati uz',
    'mutaxassis shifokor topish',
    'kardiolog qabuli online',
    'nevrolog qabuli',
    'pediatr qabuli online',
    'clinic queue system',
    'doctor profile booking',
    'appointment management system',
    'medical service platform',
    'online klinika navbati',
    'healthtech uzbekistan',
    'doccom appointment',
    'uz doctor platform',
]

DEFAULT_SEO = {
    'site_name': SITE_NAME,
    'author': SITE_AUTHOR,
    'title': 'doccom - Doktorlarga online yozilish platformasi',
    'description': "doccom orqali O'zbekistondagi shifokorlarni toping, mutaxassislarni ko'ring va online appointment booking qiling.",
    'keywords': ', '.join(SITE_KEYWORDS),
    'robots': 'index, follow',
    'canonical_url': SITE_URL,
    'og_title': 'doccom - Online doctor booking in Uzbekistan',
    'og_description': "Doctor appointment Uzbekistan bo'yicha tezkor platforma: doctor search, doctor detail va online booking bitta joyda.",
    'og_image': DEFAULT_OG_IMAGE,
    'twitter_card': 'summary_large_image',
    'twitter_title': 'doccom - Doctor appointment Uzbekistan',
    'twitter_description': "Shifokorlarni toping va doccom orqali online navbat oling.",
    'verification_meta': GOOGLE_VERIFICATION,
}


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

    admin_pw = hashlib.sha256('admin123'.encode()).hexdigest()
    c.execute(
        "INSERT OR IGNORE INTO User (full_name, email, password_hash, role) VALUES (?,?,?,?)",
        ('Admin User', 'admin@medapp.uz', admin_pw, 'admin'),
    )

    cats = [
        ('Kardiologiya', 'Yurak kasalliklari'),
        ('Nevrologiya', 'Asab tizimi'),
        ('Pediatriya', 'Bolalar shifokori'),
        ('Terapiya', 'Umumiy terapiya'),
        ('Ortopediya', 'Tayanch-harakat tizimi'),
    ]
    for cat in cats:
        c.execute("INSERT OR IGNORE INTO Category (name, discription) VALUES (?,?)", cat)

    doc_pw = hashlib.sha256('doctor123'.encode()).hexdigest()
    c.execute(
        "INSERT OR IGNORE INTO User (full_name, email, password_hash, role) VALUES (?,?,?,?)",
        ('Dr. Alisher Karimov', 'doctor@medapp.uz', doc_pw, 'doctor'),
    )
    c.execute("SELECT id FROM User WHERE email='doctor@medapp.uz'")
    doc_user = c.fetchone()
    if doc_user:
        c.execute(
            "INSERT OR IGNORE INTO DoctorProfile (user_id, full_name, description, category_id, phone_number, bio, experience_year) VALUES (?,?,?,?,?,?,?)",
            (
                doc_user['id'],
                'Dr. Alisher Karimov',
                'Yurak kasalliklari mutaxassisi',
                1,
                '+998901234567',
                '15 yillik tajribaga ega kardiolog. Moskva tibbiyot universitetini tamomlagan.',
                15,
            ),
        )

    conn.commit()
    conn.close()


def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


def build_seo(**overrides):
    seo = DEFAULT_SEO.copy()
    seo.update(overrides)
    seo['canonical_url'] = seo.get('canonical_url') or request.url
    seo['og_title'] = seo.get('og_title') or seo['title']
    seo['og_description'] = seo.get('og_description') or seo['description']
    seo['twitter_title'] = seo.get('twitter_title') or seo['title']
    seo['twitter_description'] = seo.get('twitter_description') or seo['description']
    seo['og_image'] = seo.get('og_image') or DEFAULT_OG_IMAGE
    return seo


@app.context_processor
def inject_globals():
    return {
        'default_seo': DEFAULT_SEO,
        'site_url': SITE_URL,
        'site_name': SITE_NAME,
        'site_author': SITE_AUTHOR,
        'google_verification': GOOGLE_VERIFICATION,
        'current_year': datetime.now().year,
    }


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Iltimos avval tizimga kiring', 'warning')
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)

    return decorated


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('role') not in roles:
                flash("Sizda bu sahifaga ruxsat yo'q", 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)

        return decorated

    return decorator


@app.route('/sitemap.xml')
def sitemap():
    db = get_db()
    doctors = db.execute(
        '''
        SELECT dp.id, dp.created_at
        FROM DoctorProfile dp
        ORDER BY dp.created_at DESC
        '''
    ).fetchall()
    db.close()

    pages = [
        {'loc': url_for('index', _external=True), 'lastmod': date.today().isoformat(), 'changefreq': 'daily', 'priority': '1.0'},
        {'loc': url_for('doctors', _external=True), 'lastmod': date.today().isoformat(), 'changefreq': 'daily', 'priority': '0.9'},
        {'loc': url_for('login', _external=True), 'lastmod': date.today().isoformat(), 'changefreq': 'monthly', 'priority': '0.6'},
        {'loc': url_for('register', _external=True), 'lastmod': date.today().isoformat(), 'changefreq': 'monthly', 'priority': '0.6'},
    ]

    for doctor in doctors:
        lastmod = (doctor['created_at'] or date.today().isoformat())[:10]
        pages.append(
            {
                'loc': url_for('doctor_detail', doctor_id=doctor['id'], _external=True),
                'lastmod': lastmod,
                'changefreq': 'weekly',
                'priority': '0.8',
            }
        )

    xml = render_template('sitemap.xml', pages=pages)
    return Response(xml, mimetype='application/xml')


@app.route('/robots.txt')
def robots():
    text = render_template('robots.txt', sitemap_url=url_for('sitemap', _external=True))
    return Response(text, mimetype='text/plain')


@app.route('/googlea59ec7f736971362.html')
def google_verification_file():
    return send_from_directory('static', 'googlea59ec7f736971362.html')


@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    db = get_db()
    doctors = db.execute(
        """
        SELECT dp.*, c.name AS category_name
        FROM DoctorProfile dp
        LEFT JOIN Category c ON dp.category_id = c.id
        ORDER BY dp.created_at DESC
        LIMIT 6
        """
    ).fetchall()
    total_doctors = db.execute("SELECT COUNT(*) AS c FROM DoctorProfile").fetchone()['c']
    total_categories = db.execute("SELECT COUNT(*) AS c FROM Category").fetchone()['c']
    total_appointments = db.execute("SELECT COUNT(*) AS c FROM Appointment").fetchone()['c']
    db.close()

    seo = build_seo(
        title='doccom - Doctor Appointment Uzbekistan va Online Shifokor Qabuli',
        description="doccom O'zbekistonda doctor appointment, online doctor booking, shifokor qidiruvi va tezkor tibbiy yozilish xizmatlarini taqdim etadi.",
        canonical_url=url_for('index', _external=True),
        og_title='doccom - Online doctor booking platform in Uzbekistan',
        og_description="Doktorlarni toping, profillarni ko'ring va doccom orqali online navbat oling.",
        twitter_title='doccom - Online doctor appointment Uzbekistan',
        twitter_description="Tibbiy yozilish sayti: doctor search, doctor detail va online appointment booking.",
    )
    return render_template(
        'home.html',
        doctors=doctors,
        total_doctors=total_doctors,
        total_categories=total_categories,
        total_appointments=total_appointments,
        seo=seo,
    )


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        db = get_db()
        user = db.execute(
            "SELECT * FROM User WHERE email=? AND password_hash=?",
            (email, hash_pw(password)),
        ).fetchone()
        db.close()
        if user:
            session['user_id'] = user['id']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            session['email'] = user['email']
            flash(f"Xush kelibsiz, {user['full_name']}!", 'success')
            return redirect(url_for('dashboard'))
        flash("Email yoki parol noto'g'ri", 'danger')
    seo = build_seo(
        title='Kirish - doccom account login',
        description="doccom login sahifasi orqali hisobingizga kiring, online doctor booking va appointment management xizmatlaridan foydalaning.",
        canonical_url=url_for('login', _external=True),
        robots='index, follow',
    )
    return render_template('login.html', seo=seo)


@app.route('/register', methods=['GET', 'POST'])
def register():
    register_seo = build_seo(
        title="Ro'yxatdan o'tish - doccom online appointment platform",
        description="doccom register sahifasida ism va familiya bilan ro'yxatdan o'ting, O'zbekistonda doktor qabuliga online yozilish imkoniyatidan foydalaning.",
        canonical_url=url_for('register', _external=True),
    )
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if password != confirm:
            flash('Parollar mos kelmadi', 'danger')
            return render_template('register.html', seo=register_seo)
        if len(password) < 6:
            flash("Parol kamida 6 ta belgidan iborat bo'lishi kerak", 'danger')
            return render_template('register.html', seo=register_seo)
        db = get_db()
        existing = db.execute("SELECT id FROM User WHERE email=?", (email,)).fetchone()
        if existing:
            db.close()
            flash("Bu email allaqachon ro'yxatdan o'tgan", 'danger')
            return render_template('register.html', seo=register_seo)
        db.execute(
            "INSERT INTO User (full_name, email, password_hash, role) VALUES (?,?,?,?)",
            (full_name, email, hash_pw(password), 'user'),
        )
        db.commit()
        db.close()
        flash("Muvaffaqiyatli ro'yxatdan o'tdingiz! Endi kirish mumkin.", 'success')
        return redirect(url_for('login'))
    return render_template('register.html', seo=register_seo)


@app.route('/logout')
def logout():
    session.clear()
    flash('Tizimdan chiqildi', 'info')
    return redirect(url_for('login'))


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
        recent_appointments = db.execute(
            """
            SELECT a.*, u.full_name as patient_name, dp.full_name as doctor_name
            FROM Appointment a
            JOIN User u ON a.user_id = u.id
            JOIN DoctorProfile dp ON a.doctor_id = dp.id
            ORDER BY a.created_at DESC LIMIT 5
            """
        ).fetchall()
        db.close()
        return render_template('admin/dashboard.html', stats=stats, recent_appointments=recent_appointments)

    if role == 'doctor':
        dp = db.execute("SELECT * FROM DoctorProfile WHERE user_id=?", (session['user_id'],)).fetchone()
        if dp:
            stats['appointments'] = db.execute("SELECT COUNT(*) as c FROM Appointment WHERE doctor_id=?", (dp['id'],)).fetchone()['c']
            stats['pending'] = db.execute(
                "SELECT COUNT(*) as c FROM Appointment WHERE doctor_id=? AND status='pending'",
                (dp['id'],),
            ).fetchone()['c']
            upcoming = db.execute(
                """
                SELECT a.*, u.full_name as patient_name
                FROM Appointment a JOIN User u ON a.user_id=u.id
                WHERE a.doctor_id=? ORDER BY a.time DESC LIMIT 5
                """,
                (dp['id'],),
            ).fetchall()
        else:
            upcoming = []
        db.close()
        return render_template('doctor/dashboard.html', stats=stats, upcoming=upcoming, dp=dp)

    appointments = db.execute(
        """
        SELECT a.*, dp.full_name as doctor_name, c.name as category
        FROM Appointment a
        JOIN DoctorProfile dp ON a.doctor_id=dp.id
        LEFT JOIN Category c ON dp.category_id=c.id
        WHERE a.user_id=? ORDER BY a.time DESC LIMIT 5
        """,
        (session['user_id'],),
    ).fetchall()
    doctors_count = db.execute("SELECT COUNT(*) as c FROM DoctorProfile").fetchone()['c']
    db.close()
    return render_template('user/dashboard.html', appointments=appointments, doctors_count=doctors_count)


@app.route('/doctors')
def doctors():
    db = get_db()
    doctors_list = db.execute(
        """
        SELECT dp.*, c.name as category_name, u.email
        FROM DoctorProfile dp
        LEFT JOIN Category c ON dp.category_id=c.id
        JOIN User u ON dp.user_id=u.id
        """
    ).fetchall()
    categories = db.execute("SELECT * FROM Category").fetchall()
    db.close()
    seo = build_seo(
        title="Shifokorlar ro'yxati - doccom doctors list",
        description="doccom doctors list sahifasida O'zbekistondagi mutaxassis shifokorlarni ko'ring, doctor search qiling va online appointment booking uchun mos doktor tanlang.",
        canonical_url=url_for('doctors', _external=True),
        og_title='doccom doctors list - Online shifokorlar katalogi',
        og_description="Mutaxassis shifokorlarni ko'ring va kerakli doktor qabuliga online yoziling.",
    )
    return render_template('doctors.html', doctors=doctors_list, categories=categories, seo=seo)


@app.route('/doctors/<int:doctor_id>')
def doctor_detail(doctor_id):
    db = get_db()
    doctor = db.execute(
        """
        SELECT dp.*, c.name as category_name, u.email
        FROM DoctorProfile dp
        LEFT JOIN Category c ON dp.category_id=c.id
        JOIN User u ON dp.user_id=u.id
        WHERE dp.id=?
        """,
        (doctor_id,),
    ).fetchone()
    schedules = db.execute("SELECT * FROM WorkSchedule WHERE doctor_id=? AND is_active=1", (doctor_id,)).fetchall()
    db.close()
    if not doctor:
        flash('Shifokor topilmadi', 'danger')
        return redirect(url_for('doctors'))

    doctor_keywords = ', '.join(
        [
            doctor['full_name'],
            f"{doctor['category_name'] or 'Shifokor'} uzbekistan",
            'doctor appointment uzbekistan',
            'online doctor booking uz',
            'doccom uz',
        ]
    )
    seo = build_seo(
        title=f"{doctor['full_name']} - {doctor['category_name'] or 'Shifokor'} | doccom",
        description=f"{doctor['full_name']} profili: {doctor['category_name'] or 'Shifokor'} mutaxassisi, {doctor['experience_year'] or 0} yillik tajriba. doccom orqali online appointment booking qiling.",
        keywords=doctor_keywords,
        canonical_url=url_for('doctor_detail', doctor_id=doctor_id, _external=True),
        og_title=f"{doctor['full_name']} - doccom doctor profile",
        og_description=f"{doctor['full_name']} bilan online navbat oling, ish jadvali va aloqa ma'lumotlarini ko'ring.",
        twitter_title=f"{doctor['full_name']} | doccom",
        twitter_description=f"{doctor['category_name'] or 'Shifokor'} bo'yicha doctor detail va booking sahifasi.",
    )
    return render_template('doctor_detail.html', doctor=doctor, schedules=schedules, seo=seo)


@app.route('/appointments')
@login_required
def appointments():
    db = get_db()
    role = session.get('role')
    if role == 'admin':
        appts = db.execute(
            """
            SELECT a.*, u.full_name as patient_name, dp.full_name as doctor_name
            FROM Appointment a
            JOIN User u ON a.user_id=u.id
            JOIN DoctorProfile dp ON a.doctor_id=dp.id
            ORDER BY a.time DESC
            """
        ).fetchall()
    elif role == 'doctor':
        dp = db.execute("SELECT * FROM DoctorProfile WHERE user_id=?", (session['user_id'],)).fetchone()
        appts = db.execute(
            """
            SELECT a.*, u.full_name as patient_name
            FROM Appointment a JOIN User u ON a.user_id=u.id
            WHERE a.doctor_id=? ORDER BY a.time DESC
            """,
            (dp['id'],),
        ).fetchall() if dp else []
    else:
        appts = db.execute(
            """
            SELECT a.*, dp.full_name as doctor_name, c.name as category
            FROM Appointment a
            JOIN DoctorProfile dp ON a.doctor_id=dp.id
            LEFT JOIN Category c ON dp.category_id=c.id
            WHERE a.user_id=? ORDER BY a.time DESC
            """,
            (session['user_id'],),
        ).fetchall()
    db.close()
    seo = build_seo(
        title='Appointment page - doccom booking management',
        description="doccom appointment page orqali band qilingan navbatlarni ko'ring, doctor appointment holatini boshqaring va online booking jarayonini kuzating.",
        canonical_url=url_for('appointments', _external=True),
        robots='noindex, nofollow',
    )
    return render_template('appointments.html', appointments=appts, seo=seo)


@app.route('/appointments/book/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
@role_required('user')
def book_appointment(doctor_id):
    db = get_db()
    doctor = db.execute(
        """
        SELECT dp.*, c.name as category_name FROM DoctorProfile dp
        LEFT JOIN Category c ON dp.category_id=c.id WHERE dp.id=?
        """,
        (doctor_id,),
    ).fetchone()
    schedules = db.execute("SELECT * FROM WorkSchedule WHERE doctor_id=? AND is_active=1", (doctor_id,)).fetchall()
    if request.method == 'POST':
        appt_time = request.form.get('appointment_time')
        db.execute(
            "INSERT INTO Appointment (doctor_id, user_id, status, time) VALUES (?,?,?,?)",
            (doctor_id, session['user_id'], 'pending', appt_time),
        )
        db.commit()
        db.close()
        flash('Uchrashuv muvaffaqiyatli band qilindi!', 'success')
        return redirect(url_for('appointments'))
    db.close()
    seo = build_seo(
        title=f"Appointment booking - {doctor['full_name']} | doccom" if doctor else 'Appointment booking | doccom',
        description=f"{doctor['full_name']} uchun online appointment booking sahifasi. doccom orqali tez va oson shifokor qabuliga yoziling." if doctor else DEFAULT_SEO['description'],
        canonical_url=url_for('book_appointment', doctor_id=doctor_id, _external=True),
        robots='noindex, nofollow',
    )
    return render_template('book_appointment.html', doctor=doctor, schedules=schedules, seo=seo)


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


@app.route('/admin/users')
@login_required
@role_required('admin')
def admin_users():
    db = get_db()
    users = db.execute("SELECT * FROM User ORDER BY created_at DESC").fetchall()
    db.close()
    return render_template('admin/users.html', users=users)


@app.route('/admin/doctors/add', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_add_doctor():
    db = get_db()
    categories = db.execute("SELECT * FROM Category").fetchall()
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        password = request.form.get('password', 'doctor123')
        category_id = request.form.get('category_id')
        phone_number = request.form.get('phone_number')
        bio = request.form.get('bio')
        experience_year = request.form.get('experience_year')
        description = request.form.get('description')

        existing = db.execute("SELECT id FROM User WHERE email=?", (email,)).fetchone()
        if existing:
            flash('Bu email allaqachon mavjud', 'danger')
        else:
            db.execute(
                "INSERT INTO User (full_name, email, password_hash, role) VALUES (?,?,?,?)",
                (full_name, email, hash_pw(password), 'doctor'),
            )
            user = db.execute("SELECT id FROM User WHERE email=?", (email,)).fetchone()
            db.execute(
                "INSERT INTO DoctorProfile (user_id, full_name, description, category_id, phone_number, bio, experience_year) VALUES (?,?,?,?,?,?,?)",
                (user['id'], full_name, description, category_id, phone_number, bio, experience_year),
            )
            db.commit()
            flash("Shifokor muvaffaqiyatli qo'shildi!", 'success')
            db.close()
            return redirect(url_for('doctors'))
    db.close()
    return render_template('admin/add_doctor.html', categories=categories)


@app.route('/admin/categories')
@login_required
@role_required('admin')
def admin_categories():
    db = get_db()
    cats = db.execute(
        "SELECT c.*, COUNT(dp.id) as doctor_count FROM Category c LEFT JOIN DoctorProfile dp ON c.id=dp.category_id GROUP BY c.id"
    ).fetchall()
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
    flash("Kategoriya qo'shildi", 'success')
    return redirect(url_for('admin_categories'))


@app.route('/profile')
@login_required
def profile():
    db = get_db()
    user = db.execute("SELECT * FROM User WHERE id=?", (session['user_id'],)).fetchone()
    dp = None
    schedules = []
    if session.get('role') == 'doctor':
        dp = db.execute(
            "SELECT dp.*, c.name as category_name FROM DoctorProfile dp LEFT JOIN Category c ON dp.category_id=c.id WHERE dp.user_id=?",
            (session['user_id'],),
        ).fetchone()
        if dp:
            schedules = db.execute("SELECT * FROM WorkSchedule WHERE doctor_id=?", (dp['id'],)).fetchall()
    db.close()
    return render_template('profile.html', user=user, dp=dp, schedules=schedules)


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
