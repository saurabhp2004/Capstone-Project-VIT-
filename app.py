from flask import Flask, render_template, request, redirect, session, flash, url_for
from flask_sqlalchemy import SQLAlchemy
from Crypto.Cipher import AES
import base64, os, random, smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
from PIL import Image
import io

load_dotenv()

app = Flask(__name__)
app.secret_key = "supersecretkey"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///secure.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

EMAIL = os.getenv("EMAIL")
EMAIL_PASS = os.getenv("EMAIL_PASS")

KEY = b'ThisIsASecretKey'

# ---------------- MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50))
    password = db.Column(db.String(50))
    role = db.Column(db.String(10))

class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))
    email = db.Column(db.String(50))
    salary = db.Column(db.Text)
    aadhaar = db.Column(db.Text)

class Audit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user = db.Column(db.String(50))
    action = db.Column(db.String(100))

# ---------------- ENCRYPTION ----------------

def encrypt_data(data):
    cipher = AES.new(KEY, AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(data.encode())
    return base64.b64encode(cipher.nonce + ciphertext).decode()

def decrypt_data(data):
    raw = base64.b64decode(data)
    nonce = raw[:16]
    ciphertext = raw[16:]
    cipher = AES.new(KEY, AES.MODE_EAX, nonce=nonce)
    return cipher.decrypt(ciphertext).decode()

def mask_data(data):
    return data[:3] + "********"

# ---------------- OTP EMAIL ----------------

def send_otp(email, otp):
    msg = EmailMessage()
    msg.set_content(f"Your OTP for Secure DB login is: {otp}")
    msg['Subject'] = "Secure DB Login OTP"
    msg['From'] = EMAIL
    msg['To'] = email

    server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
    server.login(EMAIL, EMAIL_PASS)
    server.send_message(msg)
    server.quit()

# ---------------- ROUTES ----------------

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]

        user = User.query.filter_by(username=u, password=p).first()
        if user:
            otp = random.randint(100000, 999999)
            session["otp"] = str(otp)
            session["temp_user"] = user.username
            send_otp(EMAIL, otp)
            return redirect("/otp")
        else:
            flash("Invalid username or password")
    return render_template("login.html")

@app.route("/otp", methods=["GET", "POST"])
def otp():
    if request.method == "POST":
        if request.form["otp"] == session.get("otp"):
            session["user"] = session.get("temp_user")
            session.pop("otp", None)
            session.pop("temp_user", None)
            return redirect("/biometric")
        else:
            flash("Wrong OTP")
    return render_template("otp.html")

# -------- FACE BIOMETRIC --------

@app.route("/biometric", methods=["GET", "POST"])
def biometric():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        # simulate fingerprint verification
        session["biometric_verified"] = True
        flash("Fingerprint verified successfully ✅")
        return redirect(url_for("dashboard"))

    return render_template("biometric.html")

# -------- DASHBOARD --------

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    if not session.get("biometric_verified"):
        return redirect("/biometric")

    user = User.query.filter_by(username=session["user"]).first()
    emps = Employee.query.all()

    rows = []
    for e in emps:
        sal = decrypt_data(e.salary)
        aad = decrypt_data(e.aadhaar)

        if user.role == "admin":
            rows.append((e.id, e.name, e.email, sal, aad))
        elif user.role == "hr":
            rows.append((e.id, e.name, e.email, sal, mask_data(aad)))
        else:
            rows.append((e.id, e.name, e.email, "****", "********"))

    log = Audit(user=user.username, action="Viewed employee data")
    db.session.add(log)
    db.session.commit()

    return render_template("dashboard.html", data=rows, role=user.role)

@app.route("/audit")
def audit():
    logs = Audit.query.all()
    return render_template("audit.html", logs=logs)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- INIT DATABASE ----------------

with app.app_context():
    db.create_all()

    if not User.query.first():
        db.session.add_all([
            User(username="admin", password="admin123", role="admin"),
            User(username="hr", password="hr123", role="hr"),
            User(username="emp", password="emp123", role="emp")
        ])

        employees = [
            ("Asha","asha@gmail.com","90000","123456789012"),
            ("Ravi","ravi@gmail.com","75000","234567890123"),
            ("Neha","neha@gmail.com","82000","345678901234"),
            ("Amit","amit@gmail.com","60000","456789012345"),
            ("Priya","priya@gmail.com","95000","567890123456"),
            ("Karan","karan@gmail.com","70000","678901234567"),
            ("Pooja","pooja@gmail.com","88000","789012345678"),
            ("Rahul","rahul@gmail.com","72000","890123456789"),
            ("Simran","simran@gmail.com","91000","901234567890"),
            ("Vikas","vikas@gmail.com","68000","112233445566"),
            ("Anjali","anjali@gmail.com","84000","223344556677"),
            ("Rohit","rohit@gmail.com","76000","334455667788"),
            ("Meera","meera@gmail.com","83000","445566778899"),
            ("Sahil","sahil@gmail.com","69000","556677889900"),
            ("Nisha","nisha@gmail.com","92000","667788990011"),
            ("Arjun","arjun@gmail.com","87000","778899001122"),
            ("Isha","isha@gmail.com","81000","889900112233"),
            ("Manoj","manoj@gmail.com","74000","990011223344"),
            ("Kriti","kriti@gmail.com","86000","101112131415"),
            ("Dev","dev@gmail.com","79000","121314151617")
        ]

        for n,e,s,a in employees:
            db.session.add(Employee(
                name=n,
                email=e,
                salary=encrypt_data(s),
                aadhaar=encrypt_data(a)
            ))

        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
