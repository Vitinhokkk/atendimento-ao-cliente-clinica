from datetime import date, datetime
import os
import re
import sqlite3
from functools import wraps
from flask import Flask, jsonify, redirect, render_template, request, session, url_for, flash
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "advance-dev-secret")
DB_NAME = "clinica.db"

SERVICE_OPTIONS = [
    "Fisioterapia",
    "Pilates",
    "Nutrição",
    "Acupuntura",
    "Avaliação Física",
    "Cinesioterapia",
    "Fisioterapia Pélvica",
    "Podoposturologia",
]

WORK_HOURS = [
    "08:00",
    "09:00",
    "10:00",
    "11:00",
    "13:00",
    "14:00",
    "15:00",
    "16:00",
    "17:00",
]


def get_initials(name):
    parts = [part[0].upper() for part in name.split() if part]
    return "".join(parts[:2]) or "AV"


def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_phone(phone):
    """Validate phone format (Brazilian format)"""
    # Remove common formatting characters
    clean_phone = re.sub(r'[^\d]', '', phone)
    # Check if has 10 or 11 digits
    return len(clean_phone) >= 10


def validate_appointment_date(appointment_date_str):
    """Ensure appointment date is not in the past"""
    try:
        appointment_date = datetime.strptime(appointment_date_str, '%Y-%m-%d').date()
        if appointment_date < date.today():
            return False, "Data deve ser igual ou posterior a hoje"
        return True, None
    except ValueError:
        return False, "Formato de data inválido"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_name TEXT NOT NULL,
                client_phone TEXT NOT NULL,
                client_email TEXT NOT NULL,
                service TEXT NOT NULL,
                appointment_date TEXT NOT NULL,
                appointment_time TEXT NOT NULL,
                notes TEXT,
                status TEXT DEFAULT 'Pendente',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id INTEGER,
                UNIQUE(appointment_date, appointment_time)
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('cliente', 'funcionario')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        columns = {row[1] for row in conn.execute("PRAGMA table_info(appointments)")}
        if "user_id" not in columns:
            conn.execute("ALTER TABLE appointments ADD COLUMN user_id INTEGER")
        conn.commit()
    finally:
        conn.close()


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, full_name, email, role, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            session.clear()
            return None
        return dict(row)
    finally:
        conn.close()


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None:
            return redirect(url_for("login"))
        return func(*args, **kwargs)

    return wrapper


def employee_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if user is None or user["role"] != "funcionario":
            return redirect(url_for("dashboard"))
        return func(*args, **kwargs)

    return wrapper


@app.route("/")
def home():
    logged_user = get_current_user()
    conn = get_connection()
    try:
        today = date.today().isoformat()
        total_appointments = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
        pending = conn.execute("SELECT COUNT(*) FROM appointments WHERE status='Pendente'").fetchone()[0]
        confirmed = conn.execute("SELECT COUNT(*) FROM appointments WHERE status='Confirmado'").fetchone()[0]
        today_appointments = conn.execute(
            "SELECT COUNT(*) FROM appointments WHERE appointment_date = ?",
            (today,),
        ).fetchone()[0]
        recent = conn.execute(
            "SELECT id, client_name, service, appointment_date, appointment_time, status FROM appointments ORDER BY created_at DESC LIMIT 5"
        ).fetchall()
        return render_template(
            "index.html",
            services=SERVICE_OPTIONS,
            total_appointments=total_appointments,
            pending=pending,
            confirmed=confirmed,
            today_appointments=today_appointments,
            recent=recent,
            working_hours=WORK_HOURS,
            logged_user=logged_user,
        )
    finally:
        conn.close()


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "cliente")

        if not all([full_name, email, password]):
            return render_template("register.html", error="Preencha todos os campos obrigatórios.")
        if len(password) < 6:
            return render_template("register.html", error="Senha deve ter pelo menos 6 caracteres.")
        if password != confirm_password:
            return render_template("register.html", error="As senhas não conferem.")
        if not validate_email(email):
            return render_template("register.html", error="E-mail inválido.")
        if role not in {"cliente", "funcionario"}:
            return render_template("register.html", error="Tipo de conta inválido.")

        conn = get_connection()
        try:
            existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                return render_template("register.html", error="Este e-mail já está cadastrado.")

            password_hash = generate_password_hash(password)
            conn.execute(
                "INSERT INTO users(full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                (full_name, email, password_hash, role),
            )
            conn.commit()
            user = conn.execute(
                "SELECT id, full_name, email, role FROM users WHERE email = ?",
                (email,),
            ).fetchone()
            session.clear()
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["full_name"] = user["full_name"]
            return redirect(url_for("dashboard"))
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_connection()
        try:
            user = conn.execute(
                "SELECT id, full_name, email, password_hash, role FROM users WHERE email = ?",
                (email,),
            ).fetchone()

            if not user or not check_password_hash(user["password_hash"], password):
                return render_template("login.html", error="E-mail ou senha inválidos.")

            session.clear()
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["full_name"] = user["full_name"]
            return redirect(url_for("dashboard"))
        finally:
            conn.close()

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    user = get_current_user()
    flash_message = session.pop("flash_message", None)
    conn = get_connection()
    try:
        today = date.today().isoformat()

        if user["role"] == "funcionario":
            total_appointments = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
            pending = conn.execute("SELECT COUNT(*) FROM appointments WHERE status='Pendente'").fetchone()[0]
            confirmed = conn.execute("SELECT COUNT(*) FROM appointments WHERE status='Confirmado'").fetchone()[0]
            today_count = conn.execute(
                "SELECT COUNT(*) FROM appointments WHERE appointment_date = ?",
                (today,),
            ).fetchone()[0]
            recent = conn.execute(
                "SELECT id, client_name, service, appointment_date, appointment_time, status FROM appointments ORDER BY created_at DESC LIMIT 8"
            ).fetchall()
            pending_queue = conn.execute(
                "SELECT id, client_name, service, appointment_date, appointment_time FROM appointments WHERE status='Pendente' ORDER BY appointment_date, appointment_time LIMIT 6"
            ).fetchall()
            top_service = conn.execute(
                "SELECT service, COUNT(*) AS total FROM appointments GROUP BY service ORDER BY total DESC LIMIT 1"
            ).fetchone()
            return render_template(
                "dashboard.html",
                user=user,
                dashboard_type="funcionario",
                total_appointments=total_appointments,
                pending=pending,
                confirmed=confirmed,
                today_count=today_count,
                recent=recent,
                pending_queue=pending_queue,
                top_service=top_service,
                flash_message=flash_message,
                initials=get_initials(user["full_name"]),
                plan_label="Operação clínica",
            )

        bookings = conn.execute(
            "SELECT id, client_name, service, appointment_date, appointment_time, status, notes FROM appointments WHERE user_id = ? ORDER BY appointment_date, appointment_time",
            (user["id"],),
        ).fetchall()
        upcoming = [booking for booking in bookings if booking["appointment_date"] >= today]
        recent_bookings = sorted(bookings, key=lambda row: row["appointment_date"], reverse=True)[:5]
        favorite_service = conn.execute(
            "SELECT service, COUNT(*) AS total FROM appointments WHERE user_id = ? GROUP BY service ORDER BY total DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
        last_booking = conn.execute(
            "SELECT service, appointment_date, appointment_time, status FROM appointments WHERE user_id = ? ORDER BY appointment_date DESC, appointment_time DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
        confirmed_count = sum(1 for booking in bookings if booking["status"] == "Confirmado")
        completion_rate = round((confirmed_count / len(bookings)) * 100) if bookings else 0

        return render_template(
            "dashboard.html",
            user=user,
            dashboard_type="cliente",
            bookings=bookings,
            upcoming=upcoming,
            recent_bookings=recent_bookings,
            favorite_service=favorite_service,
            last_booking=last_booking,
            confirmed_count=confirmed_count,
            pending_count=sum(1 for booking in bookings if booking["status"] == "Pendente"),
            total_bookings=len(bookings),
            upcoming_bookings=len(upcoming),
            completion_rate=completion_rate,
            flash_message=flash_message,
            initials=get_initials(user["full_name"]),
            plan_label="Acompanhamento completo",
        )
    finally:
        conn.close()


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = get_current_user()
    conn = get_connection()

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()

        if not full_name or not email:
            return render_template("profile.html", user=user, error="Nome e e-mail são obrigatórios.")

        try:
            conn.execute(
                "UPDATE users SET full_name = ?, email = ? WHERE id = ?",
                (full_name, email, user["id"]),
            )
            conn.commit()
            session["full_name"] = full_name
            session["email"] = email
            session["flash_message"] = "Perfil atualizado com sucesso."
            conn.close()
            return redirect(url_for("dashboard"))
        except sqlite3.IntegrityError:
            conn.close()
            return render_template("profile.html", user=user, error="Este e-mail já está sendo usado por outra conta.")

    conn.close()
    return render_template("profile.html", user=user, initials=get_initials(user["full_name"]), plan_label="Conta conectada")


@app.route("/api/slots")
def api_slots():
    date = request.args.get("date")
    if not date:
        return jsonify({"error": "Data obrigatória"}), 400

    conn = get_connection()
    try:
        booked = {
            row["appointment_time"]
            for row in conn.execute(
                "SELECT appointment_time FROM appointments WHERE appointment_date = ?",
                (date,),
            ).fetchall()
        }
        available = [slot for slot in WORK_HOURS if slot not in booked]
        return jsonify({"date": date, "available": available})
    finally:
        conn.close()


@app.route("/book", methods=["POST"])
def book():
    client_name = request.form.get("client_name", "").strip()
    client_phone = request.form.get("client_phone", "").strip()
    client_email = request.form.get("client_email", "").strip().lower()
    service = request.form.get("service", "").strip()
    appointment_date = request.form.get("appointment_date", "").strip()
    appointment_time = request.form.get("appointment_time", "").strip()
    notes = request.form.get("notes", "").strip()

    if not all([client_name, client_phone, client_email, service, appointment_date, appointment_time]):
        return redirect(url_for("home"))

    # Validate email
    if not validate_email(client_email):
        session["error"] = "E-mail inválido."
        return redirect(url_for("home"))

    # Validate phone
    if not validate_phone(client_phone):
        session["error"] = "Telefone inválido."
        return redirect(url_for("home"))

    # Validate appointment date
    is_valid, error_msg = validate_appointment_date(appointment_date)
    if not is_valid:
        session["error"] = error_msg
        return redirect(url_for("home"))

    # Validate service
    if service not in SERVICE_OPTIONS:
        session["error"] = "Serviço inválido."
        return redirect(url_for("home"))

    conn = get_connection()
    try:
        try:
            user_id = session.get("user_id")
            conn.execute(
                """
                INSERT INTO appointments(client_name, client_phone, client_email, service, appointment_date, appointment_time, notes, status, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Pendente', ?)
                """,
                (client_name, client_phone, client_email, service, appointment_date, appointment_time, notes, user_id),
            )
            conn.commit()
            if user_id:
                session["flash_message"] = f"Agendamento enviado para {appointment_date} às {appointment_time}. Seu painel foi atualizado."
                return redirect(url_for("dashboard"))
            else:
                session["success"] = f"Agendamento realizado com sucesso para {appointment_date} às {appointment_time}!"
                return redirect(url_for("home"))
        except sqlite3.IntegrityError:
            session["error"] = "Este horário já foi agendado. Escolha outro."
            return redirect(url_for("home"))
    finally:
        conn.close()

    return redirect(url_for("home"))


@app.route("/admin")
@employee_required
def admin():
    user = get_current_user()
    conn = get_connection()
    try:
        appointments = conn.execute(
            "SELECT id, client_name, client_phone, client_email, service, appointment_date, appointment_time, notes, status, created_at FROM appointments ORDER BY appointment_date, appointment_time"
        ).fetchall()
        return render_template("admin.html", appointments=appointments, user=user)
    finally:
        conn.close()


@app.route("/admin/<int:appointment_id>/status", methods=["POST"])
@employee_required
def update_status(appointment_id):
    status = request.form.get("status")
    if status not in {"Pendente", "Confirmado", "Cancelado"}:
        return redirect(url_for("admin"))

    conn = get_connection()
    try:
        conn.execute("UPDATE appointments SET status = ? WHERE id = ?", (status, appointment_id))
        conn.commit()
    finally:
        conn.close()

    return redirect(url_for("admin"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
