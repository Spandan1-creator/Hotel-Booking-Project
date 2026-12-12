
from flask import Flask, render_template, request, redirect, session, url_for
import mysql.connector
from datetime import date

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


# --------------------------------
# HOTEL SEARCH
# --------------------------------

@app.route("/search", methods=["POST"])
def search():

    # GET CUSTOMER INPUT
    city = request.form["city"].strip()
    checkin = request.form["checkin"]
    checkout = request.form["checkout"]

    rooms = int(request.form["rooms"])
    room_type = request.form["room_type"]
    guests = int(request.form["guests"])

    # CONVERT TEXT INTO DATES
    checkin_date = date.fromisoformat(checkin)
    checkout_date = date.fromisoformat(checkout)

    today = date.today()

    # CHECK DATES
    if checkin_date < today:
        return "Check-in date cannot be in the past.", 400

    if checkout_date <= checkin_date:
        return "Check-out must be after check-in.", 400

    # CALCULATE NUMBER OF NIGHTS
    nights = (checkout_date - checkin_date).days

    if nights > 30:
        return "Maximum stay is 30 days.", 400

    # CHECK ADVANCE BOOKING
    advance_days = (checkin_date - today).days

    if advance_days > 90:
        return "Bookings can only be made 90 days in advance.", 400

    # CHECK ROOM AND GUEST INPUT
    if rooms < 1 or guests < 1:
        return "Invalid room or guest number.", 400

    # MAXIMUM GUESTS
    if room_type == "Standard":
        max_guests = 1

    elif room_type == "Double":
        max_guests = 2

    elif room_type == "Family":
        max_guests = 4

    else:
        return "Invalid room type.", 400

    if guests > max_guests:
        return "Too many guests for this room type.", 400

    # CHECK SEASON
    if checkin_date.month in [4, 5, 6, 7, 8, 11, 12]:
        season = "Peak"
    else:
        season = "Off-peak"

    # CHECK DISCOUNT
    if advance_days >= 80:
        discount = 30

    elif advance_days >= 60:
        discount = 20

    elif advance_days >= 45:
        discount = 10

    else:
        discount = 0

    # CONNECT TO DATABASE
    connection = get_db_connection()

    cursor = connection.cursor(dictionary=True)

    # FIND MATCHING HOTELS AND ROOM TYPES
    cursor.execute(
        """
        SELECT
            hotels.*,
            rooms.total_rooms,
            rooms.max_guests
        FROM hotels
        JOIN rooms
        ON hotels.hotel_id = rooms.hotel_id
        WHERE hotels.city LIKE %s
        AND rooms.room_type = %s
        AND rooms.max_guests >= %s
        AND rooms.total_rooms >= %s
        """,
        ("%" + city + "%", room_type, guests, rooms)
    )

    hotels = cursor.fetchall()

    cursor.close()
    connection.close()

    # CALCULATE PRICE FOR EACH HOTEL
    for hotel in hotels:

        if season == "Peak":
            standard_price = float(
                hotel["standard_peak_price"]
            )
        else:
            standard_price = float(
                hotel["standard_offpeak_price"]
            )

        # ROOM TYPE PRICE
        if room_type == "Standard":
            room_price = standard_price

        elif room_type == "Double":
            room_price = standard_price * 1.20

            # EXTRA CHARGE FOR SECOND GUEST
            if guests == 2:
                room_price += standard_price * 0.10

        else:
            room_price = standard_price * 1.50

        # CALCULATE TOTAL PRICE
        subtotal = room_price * nights * rooms

        # APPLY ADVANCE BOOKING DISCOUNT
        discount_amount = subtotal * discount / 100

        final_price = subtotal - discount_amount

        # STORE CALCULATED VALUES
        hotel["room_price"] = round(room_price, 2)
        hotel["subtotal"] = round(subtotal, 2)
        hotel["discount_amount"] = round(
            discount_amount, 2
        )
        hotel["final_price"] = round(final_price, 2)

    return render_template(
        "search_results.html",
        hotels=hotels,
        city=city,
        checkin=checkin,
        checkout=checkout,
        nights=nights,
        rooms=rooms,
        guests=guests,
        room_type=room_type,
        season=season,
        discount=discount
    )


# --------------------------------
# HOTEL BOOKING
# --------------------------------

@app.route("/book/<int:hotel_id>", methods=["GET", "POST"])
def book_hotel(hotel_id):

    # CUSTOMER MUST BE LOGGED IN
    if "user_id" not in session:
        return redirect(url_for("login"))

    # GET SEARCH DETAILS
    city = request.args.get("city")
    checkin = request.args.get("checkin")
    checkout = request.args.get("checkout")
    room_type = request.args.get("room_type")
    rooms = request.args.get("rooms")
    guests = request.args.get("guests")
    price = request.args.get("price")

    # IF DETAILS ARE MISSING, STOP
    if not all([checkin, checkout, room_type,
                rooms, guests, price]):
        return "Please search for a hotel first.", 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM hotels WHERE hotel_id = %s",
        (hotel_id,)
    )

    hotel = cursor.fetchone()

    if not hotel:
        cursor.close()
        connection.close()
        return "Hotel not found.", 404

    # DISPLAY BOOKING PAGE
    if request.method == "GET":

        cursor.close()
        connection.close()

        return render_template(
            "booking.html",
            hotel=hotel,
            checkin=checkin,
            checkout=checkout,
            room_type=room_type,
            rooms=int(rooms),
            guests=int(guests),
            price=float(price)
        )

    # SAVE BOOKING AFTER PAYMENT SIMULATION

    cursor.execute(
        """
        SELECT room_id
        FROM rooms
        WHERE hotel_id = %s
        AND room_type = %s
        """,
        (hotel_id, room_type)
    )

    room = cursor.fetchone()

    if not room:
        cursor.close()
        connection.close()
        return "Room type not found.", 404

    cursor.execute(
        """
        INSERT INTO bookings
        (
            user_id,
            room_id,
            currency_id,
            check_in,
            check_out,
            guests,
            number_of_rooms,
            total_price,
            discount,
            cancellation_charge,
            booking_status,
            payment_status
        )
        VALUES (%s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s)
        """,
        (
            session["user_id"],
            room["room_id"],
            1,
            checkin,
            checkout,
            int(guests),
            int(rooms),
            float(price),
            0,
            0,
            "Confirmed",
            "Paid"
        )
    )

    # GET NEW BOOKING ID
    booking_id = cursor.lastrowid

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(
        url_for("booking_receipt",
                booking_id=booking_id)
    )


# --------------------------------
# BOOKING RECEIPT
# --------------------------------

@app.route("/receipt/<int:booking_id>")
def booking_receipt(booking_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT bookings.*, hotels.hotel_name
        FROM bookings
        JOIN rooms
        ON bookings.room_id = rooms.room_id
        JOIN hotels
        ON rooms.hotel_id = hotels.hotel_id
        WHERE bookings.booking_id = %s
        AND bookings.user_id = %s
        """,
        (booking_id, session["user_id"])
    )

    booking = cursor.fetchone()

    cursor.close()
    connection.close()

    if not booking:
        return "Booking not found.", 404

    return render_template(
        "receipt.html",
        booking=booking
    )


# --------------------------------
# MY BOOKINGS
# --------------------------------

@app.route("/my-bookings")
def my_bookings():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT bookings.*, hotels.hotel_name
        FROM bookings
        JOIN rooms
        ON bookings.room_id = rooms.room_id
        JOIN hotels
        ON rooms.hotel_id = hotels.hotel_id
        WHERE bookings.user_id = %s
        ORDER BY bookings.booking_id DESC
        """,
        (session["user_id"],)
    )

    bookings = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "my_bookings.html",
        bookings=bookings
    )


if __name__ == "__main__":
    app.run(debug=True)
