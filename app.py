from flask import Flask, request, jsonify, session, send_from_directory
from pathlib import Path
import sqlite3, os, secrets, hashlib, hmac
from datetime import datetime, date
from functools import wraps
from contextlib import contextmanager

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "data" / "curated4u.db"
STATIC = BASE / "static"
app = Flask(__name__, static_folder=str(STATIC), static_url_path="")
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, reference TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL,
            event_type TEXT NOT NULL, event_date TEXT NOT NULL, guests INTEGER NOT NULL,
            location TEXT NOT NULL, requirements TEXT DEFAULT '', status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS enquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT, reference TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT DEFAULT '',
            subject TEXT DEFAULT '', category TEXT DEFAULT '', message TEXT NOT NULL,
            status TEXT DEFAULT 'New', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS event_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT, reference TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL,
            event_type TEXT NOT NULL, theme TEXT DEFAULT '', event_date TEXT NOT NULL,
            guests INTEGER NOT NULL, location TEXT NOT NULL, package_name TEXT NOT NULL,
            services TEXT NOT NULL, estimated_budget REAL NOT NULL, selected_budget REAL,
            requirements TEXT DEFAULT '', status TEXT DEFAULT 'Planning Request Submitted',
            created_at TEXT NOT NULL
        );
        """)
init_db()

def clean(value, limit=2000):
    return str(value or "").strip()[:limit]

def valid_email(value):
    return "@" in value and "." in value.rsplit("@", 1)[-1]

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return jsonify({"error": "Admin login required"}), 401
        return fn(*args, **kwargs)
    return wrapper

@app.get("/")
def home():
    return send_from_directory(STATIC, "index.html")

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "application": "CURATED4U API"})

@app.post("/api/bookings")
def create_booking():
    d = request.get_json(silent=True) or {}
    name, email, phone = clean(d.get("name"),120), clean(d.get("email"),180), clean(d.get("phone"),20)
    event_type, event_date = clean(d.get("eventType"),100), clean(d.get("date"),20)
    location, requirements = clean(d.get("location"),250), clean(d.get("requirements"),2000)
    try: guests = int(d.get("guests", 0))
    except (TypeError, ValueError): guests = 0
    if not all([name,email,phone,event_type,event_date,location]) or not valid_email(email) or not phone.isdigit() or len(phone)!=10 or guests<1:
        return jsonify({"error":"Please provide valid details in all required fields."}), 400
    try:
        if date.fromisoformat(event_date) < date.today(): return jsonify({"error":"Event date cannot be in the past."}),400
    except ValueError: return jsonify({"error":"Please provide a valid event date."}),400
    ref = "CU" + secrets.token_hex(4).upper()
    with db() as con:
        con.execute("INSERT INTO bookings(reference,name,email,phone,event_type,event_date,guests,location,requirements,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
          (ref,name,email,phone,event_type,event_date,guests,location,requirements,datetime.now().isoformat(timespec="seconds")))
    return jsonify({"message":"Booking request saved successfully.","reference":ref}),201

@app.post("/api/enquiries")
def create_enquiry():
    d=request.get_json(silent=True) or {}
    name,email,message=clean(d.get("name"),120),clean(d.get("email"),180),clean(d.get("message"),3000)
    phone=clean(d.get("phone"),20)
    if not name or not valid_email(email) or len(message)<10:
        return jsonify({"error":"Enter your name, a valid email and a message of at least 10 characters."}),400
    if phone and (not phone.isdigit() or len(phone)!=10):
        return jsonify({"error":"Phone number must contain 10 digits."}),400
    ref="MSG"+secrets.token_hex(4).upper()
    with db() as con:
        con.execute("INSERT INTO enquiries(reference,name,email,phone,subject,category,message,created_at) VALUES(?,?,?,?,?,?,?,?)",
          (ref,name,email,phone,clean(d.get("subject"),180),clean(d.get("category"),100),message,datetime.now().isoformat(timespec="seconds")))
    return jsonify({"message":"Enquiry submitted successfully.","reference":ref}),201

@app.post("/api/plans")
def create_plan():
    d=request.get_json(silent=True) or {}
    name,email,phone=clean(d.get("customerName"),120),clean(d.get("email"),180),clean(d.get("phone"),20)
    event_type,event_date=clean(d.get("eventType"),100),clean(d.get("eventDate"),20)
    location=clean(d.get("location"),250)
    try: guests=int(d.get("guests",0)); estimate=float(d.get("estimatedBudget",0)); selected=float(d.get("selectedBudget",0))
    except (TypeError,ValueError): return jsonify({"error":"Guest count and budget must be valid numbers."}),400
    services=d.get("services",[])
    if not all([name,valid_email(email),phone.isdigit() and len(phone)==10,event_type,event_date,location]) or guests<1 or not isinstance(services,list) or not services:
        return jsonify({"error":"Please complete all required fields and select at least one service."}),400
    try:
        if date.fromisoformat(event_date)<date.today(): return jsonify({"error":"Event date cannot be in the past."}),400
    except ValueError: return jsonify({"error":"Please provide a valid event date."}),400
    ref="PLAN"+secrets.token_hex(4).upper()
    with db() as con:
        con.execute("""INSERT INTO event_plans(reference,name,email,phone,event_type,theme,event_date,guests,location,package_name,services,estimated_budget,selected_budget,requirements,created_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (ref,name,email,phone,event_type,clean(d.get("theme"),80),event_date,guests,location,clean(d.get("package"),40),",".join(map(str,services)),estimate,selected,clean(d.get("requirements"),2000),datetime.now().isoformat(timespec="seconds")))
    return jsonify({"message":"Your event plan has been submitted.","reference":ref,"estimatedBudget":estimate}),201

@app.post("/api/admin/login")
def admin_login():
    d=request.get_json(silent=True) or {}
    username=os.environ.get("ADMIN_USERNAME","admin")
    password=os.environ.get("ADMIN_PASSWORD","Admin@123")
    if hmac.compare_digest(clean(d.get("username"),80),username) and hmac.compare_digest(str(d.get("password","")),password):
        session["admin"]=True
        return jsonify({"message":"Logged in"})
    return jsonify({"error":"Incorrect username or password"}),401

@app.post("/api/admin/logout")
def admin_logout():
    session.clear()
    return jsonify({"message":"Logged out"})

@app.get("/api/admin/summary")
@admin_required
def admin_summary():
    with db() as con:
        result={}
        for table in ("bookings","enquiries","event_plans"):
            result[table]=con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        result["pending_bookings"]=con.execute("SELECT COUNT(*) FROM bookings WHERE status='Pending'").fetchone()[0]
    return jsonify(result)

@app.get("/api/admin/<kind>")
@admin_required
def admin_list(kind):
    tables={"bookings":"bookings","enquiries":"enquiries","plans":"event_plans"}
    if kind not in tables: return jsonify({"error":"Unknown record type"}),404
    with db() as con:
        rows=con.execute(f"SELECT * FROM {tables[kind]} ORDER BY id DESC LIMIT 500").fetchall()
    return jsonify([dict(r) for r in rows])

@app.patch("/api/admin/<kind>/<int:item_id>")
@admin_required
def admin_update(kind,item_id):
    tables={"bookings":"bookings","enquiries":"enquiries","plans":"event_plans"}
    allowed={"bookings":["Pending","Confirmed","Completed","Cancelled"],"enquiries":["New","In Progress","Resolved"],"plans":["Planning Request Submitted","Contacted","Confirmed","Closed"]}
    if kind not in tables: return jsonify({"error":"Unknown record type"}),404
    status=clean((request.get_json(silent=True) or {}).get("status"),60)
    if status not in allowed[kind]: return jsonify({"error":"Invalid status"}),400
    with db() as con:
        cur=con.execute(f"UPDATE {tables[kind]} SET status=? WHERE id=?",(status,item_id))
        if cur.rowcount==0: return jsonify({"error":"Record not found"}),404
    return jsonify({"message":"Status updated"})

@app.get("/admin")
def admin_page():
    return send_from_directory(STATIC,"admin.html")

@app.errorhandler(404)
def not_found(_):
    if request.path.startswith("/api/"): return jsonify({"error":"API endpoint not found"}),404
    return "Page not found",404

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=int(os.environ.get("PORT",5000)),debug=True)
