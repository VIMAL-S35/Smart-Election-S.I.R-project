from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
from datetime import date
import random

app = Flask(__name__)
app.secret_key = "smart_sir_secret_2026"

def calculate_age(dob):
    today = date.today()
    return today.year - dob.year - (
        (today.month, today.day) < (dob.month, dob.day)
    )

def generate_voter_id():
    return "TN" + str(random.randint(100000, 999999))    


@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# ---------------- DATABASE CONNECTION ----------------
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="myproject2026",
    database="smart_sir_2026"
)

cursor = db.cursor(dictionary=True)

# ---------------- LANDING PAGE ----------------
@app.route("/")
def landing():
    return render_template("landing.html")


# ---------------- CHECK LOGIN ----------------
@app.route("/check-login")
def check_login():
    next_page = request.args.get("next")

    if "user" in session:
        return redirect("/" + next_page)
    else:
        return redirect(url_for("login", next=next_page))


# ---------------- SIGNUP ----------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    message = ""

    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        try:
            cursor.execute(
                "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                (name, email, password)
            )
            db.commit()
            return redirect(url_for("login"))
        except:
            message = "Email already registered"

    return render_template("signup.html", msg=message)


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    
    if "user" in session:
        return redirect("/")

    next_page = request.args.get("next")
    msg = ""

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        cursor.execute(
            "SELECT * FROM users WHERE email=%s AND password=%s",
            (email, password)
        )
        user = cursor.fetchone()

        if user:
            session["user"] = user["email"]
            return redirect("/" + next_page) if next_page else redirect("/")
        else:
            msg = "Invalid email or password"

    return render_template("login.html", msg=msg)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ---------------- VOTER VERIFICATION ----------------
@app.route("/verify", methods=["GET", "POST"])
def verify():
    if "user" not in session:
        return redirect(url_for("login", next="verify"))
    voter = None
    msg = ""
    if request.method == "POST":
        voter_id = request.form.get("voter_id", "").strip()
        name = request.form.get("name", "").strip()
        age = request.form.get("age", "").strip()
        address = request.form.get("address", "").strip()
        if not voter_id or not name or not age or not address:
            msg = " All fields are required"
            return render_template("verify.html", msg=msg)
        cursor.execute(
            """
            SELECT * FROM old_voters
            WHERE voter_id = %s
            AND age = %s
            AND REPLACE(LOWER(name), ' ', '') =
                REPLACE(LOWER(%s), ' ', '')
            AND REPLACE(LOWER(address), ' ', '') =
                REPLACE(LOWER(%s), ' ', '')
            """,
            (voter_id, age, name, address)
        )
        voter = cursor.fetchone()
        if voter:
            cursor.execute(
                "DELETE FROM new_voters WHERE voter_id = %s",
                (voter_id,)
            )
            cursor.execute(
                """
                INSERT INTO new_voters
                (voter_id, name, age, mobile, address, status)
                VALUES (%s, %s, %s, %s, %s, 'Verified')
                """,
                (
                    voter["voter_id"],
                    voter["name"],
                    voter["age"],
                    voter["mobile"],
                    voter["address"]
                )
            )

            db.commit()
            msg = " Voter verified successfully"

        else:
            msg = " Voter details do not match"

    return render_template("verify.html", voter=voter, msg=msg)
# ---------------- NEW VOTER REGISTRATION ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user" not in session:
        return redirect(url_for("login", next="register"))

    msg = ""

    if request.method == "POST":
        name = request.form["name"]
        dob = request.form["dob"]
        address = request.form["address"]
        mobile = request.form["mobile"]

        dob_date = date.fromisoformat(dob)
        today = date.today()
        age = today.year - dob_date.year - (
            (today.month, today.day) < (dob_date.month, dob_date.day)
        )

        if age < 18:
            msg = " You are under 18. Not eligible for Voter ID"
            return render_template("register.html", msg=msg)

        voter_id = "TN" + str(random.randint(100000, 999999))

        cursor.execute("""
            INSERT INTO new_voters
            (voter_id, name, age, mobile, address, status)
            VALUES (%s, %s, %s, %s, %s, 'New')
        """, (voter_id, name, age, mobile, address))

        db.commit()

        return redirect(url_for("new_voters"))

    return render_template("register.html", msg=msg)



# ---------------- VIEW OLD VOTERS ----------------
@app.route("/old-voters")
def old_voters():
    if "user" not in session:
        return redirect(url_for("login", next="old-voters"))

    cursor.execute("SELECT * FROM old_voters")
    voters = cursor.fetchall()
    return render_template("old_voters.html", voters=voters)


# ---------------- VIEW NEW VOTERS ----------------
@app.route("/new-voters")
def new_voters():
    if "user" not in session:
        return redirect(url_for("login", next="new-voters"))

    cursor.execute("SELECT * FROM new_voters")
    voters = cursor.fetchall()
    return render_template("new_voters.html", voters=voters)


# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
