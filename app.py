
from flask import Flask, render_template, request, redirect, session
import mysql.connector

# PASSWORD SECURITY
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# SESSION SECURITY
app.config["SECRET_KEY"] = "replace-this-with-a-random-secret-key"


# --------------------------------
# DATABASE CONNECTION
# --------------------------------

def get_db_connection():

    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="mysqlroot",
        database="world_hotels"
    )

    return connection


# --------------------------------
# HOMEPAGE
# --------------------------------

@app.route("/")
def home():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM hotels")
    hotels = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("index.html", hotels=hotels)


# --------------------------------
# DISPLAY HOTELS
# --------------------------------

@app.route("/hotels")
def hotels():

    city = request.args.get("city", "")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if city:
        cursor.execute(
            "SELECT * FROM hotels WHERE city LIKE %s",
            ("%" + city + "%",)
        )
    else:
        cursor.execute("SELECT * FROM hotels")

    hotels = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("hotels.html", hotels=hotels)


# --------------------------------
# HOTEL DETAILS
# --------------------------------

@app.route("/hotel/<int:hotel_id>")
def hotel_details(hotel_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM hotels WHERE hotel_id = %s",
        (hotel_id,)
    )

    hotel = cursor.fetchone()

    cursor.close()
    connection.close()

    if hotel is None:
        return "Hotel not found", 404

    return render_template("hotel_details.html", hotel=hotel)


# --------------------------------
# CUSTOMER REGISTRATION
# --------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if not name or not email or not password:
            return render_template(
                "register.html",
                error="Please fill in all fields."
            )

        if password != confirm_password:
            return render_template(
                "register.html",
                error="Passwords do not match."
            )

        if len(password) < 8:
            return render_template(
                "register.html",
                error="Password must contain at least 8 characters."
            )

        # HASH THE PASSWORD
        hashed_password = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:

            # CHECK WHETHER EMAIL ALREADY EXISTS
            cursor.execute(
                "SELECT user_id FROM users WHERE email = %s",
                (email,)
            )

            existing_user = cursor.fetchone()

            if existing_user:
                return render_template(
                    "register.html",
                    error="This email is already registered."
                )

            # SAVE NEW CUSTOMER
            cursor.execute(
                """
                INSERT INTO users (name, email, password, role)
                VALUES (%s, %s, %s, 'customer')
                """,
                (name, email, hashed_password)
            )

            connection.commit()

            return redirect("/login")

        finally:
            cursor.close()
            connection.close()

    return render_template("register.html")


# --------------------------------
# CUSTOMER LOGIN
# --------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:

            cursor.execute(
                "SELECT * FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password"], password
            ):

                # CLEAR OLD SESSION
                session.clear()

                # SAVE USER INFORMATION IN SESSION
                session["user_id"] = user["user_id"]
                session["name"] = user["name"]
                session["role"] = user["role"]

                if user["role"] == "admin":
                    return redirect("/admin")

                return redirect("/")

            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        finally:
            cursor.close()
            connection.close()

    return render_template("login.html")


# --------------------------------
# CUSTOMER LOGOUT
# --------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# --------------------------------
# ADMIN DASHBOARD
# --------------------------------

@app.route("/admin")
def admin_dashboard():

    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access denied! Admins only.", 403

    return render_template("admin/dashboard.html")


if __name__ == "__main__":
    app.run(debug=True)
