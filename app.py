import os, random, sqlite3, secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "klubnichka.sqlite3")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "CHANGE-ME-before-public-launch")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
)

START_BALANCE = 1000
SYMBOLS = ["🍓", "🍒", "7️⃣", "🍋", "🔔", "⭐", "🍇"]

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            balance INTEGER NOT NULL DEFAULT 1000,
            is_admin INTEGER NOT NULL DEFAULT 0
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS spins(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            bet INTEGER NOT NULL,
            result TEXT NOT NULL,
            prize INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        admin_name = os.environ.get("ADMIN_USERNAME")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if admin_name and admin_password:
            found = con.execute("SELECT id FROM users WHERE username=?", (admin_name,)).fetchone()
            if not found:
                con.execute(
                    "INSERT INTO users(username,password_hash,balance,is_admin) VALUES(?,?,?,1)",
                    (admin_name, generate_password_hash(admin_password), START_BALANCE)
                )
            else:
                con.execute("UPDATE users SET is_admin=1 WHERE username=?", (admin_name,))

def current_user():
    if "user_id" not in session:
        return None
    with db() as con:
        return con.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user():
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user or not user["is_admin"]:
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(24)
    return session["_csrf"]

@app.context_processor
def inject_globals():
    return {"csrf_token": csrf_token, "me": current_user()}

@app.before_request
def check_csrf():
    if request.method == "POST":
        sent = request.form.get("_csrf", "")
        if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
            abort(400, "Проверка безопасности не пройдена. Обновите страницу.")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(username) > 24 or not username.replace("_","").isalnum():
            flash("Логин: 3–24 символа, только буквы, цифры и _.")
        elif len(password) < 10:
            flash("Пароль должен быть не короче 10 символов.")
        else:
            try:
                with db() as con:
                    cur = con.execute(
                        "INSERT INTO users(username,password_hash,balance) VALUES(?,?,?)",
                        (username, generate_password_hash(password), START_BALANCE)
                    )
                    session.clear()
                    session["user_id"] = cur.lastrowid
                    return redirect(url_for("game"))
            except sqlite3.IntegrityError:
                flash("Такой логин уже занят.")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("admin") if user["is_admin"] else url_for("game"))
        flash("Неверный логин или пароль.")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/game")
@login_required
def game():
    return render_template("game.html", user=current_user())

@app.route("/spin", methods=["POST"])
@login_required
def spin():
    user = current_user()
    try:
        bet = int(request.form.get("bet", "10"))
    except ValueError:
        abort(400)
    if bet not in (10, 20, 50, 100):
        abort(400, "Недопустимая ставка.")
    if user["balance"] < bet:
        flash("Не хватает виртуальных очков.")
        return redirect(url_for("game"))

    result = [random.choice(SYMBOLS) for _ in range(3)]
    multiplier = 0
    if result[0] == result[1] == result[2]:
        multiplier = {"🍓": 15, "7️⃣": 10, "🍒": 6}.get(result[0], 4)
    elif result.count("🍓") == 2:
        multiplier = 2
    prize = bet * multiplier

    with db() as con:
        con.execute("UPDATE users SET balance=balance-?+? WHERE id=?", (bet, prize, user["id"]))
        con.execute(
            "INSERT INTO spins(user_id,bet,result,prize) VALUES(?,?,?,?)",
            (user["id"], bet, " ".join(result), prize)
        )
    return render_template("game.html", user=current_user(), result=result, prize=prize, bet=bet)

@app.route("/admin")
@login_required
@admin_required
def admin():
    with db() as con:
        users = con.execute("SELECT id,username,balance,is_admin FROM users ORDER BY id DESC").fetchall()
        stats = con.execute("SELECT COUNT(*) AS spins, COALESCE(SUM(prize),0) AS prizes FROM spins").fetchone()
        recent = con.execute("""SELECT users.username,spins.bet,spins.result,spins.prize,spins.created_at
            FROM spins JOIN users ON users.id=spins.user_id ORDER BY spins.id DESC LIMIT 20""").fetchall()
    return render_template("admin.html", users=users, stats=stats, recent=recent)

@app.route("/admin/balance", methods=["POST"])
@login_required
@admin_required
def admin_balance():
    try:
        user_id = int(request.form.get("user_id", ""))
        amount = int(request.form.get("amount", ""))
    except ValueError:
        abort(400)
    if amount < -1000000 or amount > 1000000:
        abort(400)
    with db() as con:
        con.execute("UPDATE users SET balance=MAX(0,balance+?) WHERE id=? AND is_admin=0", (amount,user_id))
    flash("Виртуальный баланс обновлён.")
    return redirect(url_for("admin"))

@app.errorhandler(403)
def forbidden(_):
    return "Доступ запрещён.", 403

init_db()

if __name__ == "__main__":
    # Для локальной проверки. Для публичного запуска используйте production-сервер,
    # HTTPS и сильные переменные окружения из README.
    app.run(host="127.0.0.1", port=5000, debug=False)
