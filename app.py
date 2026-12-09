
from flask import Flask
import mysql.connector

app = Flask(__name__)

# DATABASE CONNECTION
def get_db_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="mysqlroot",
        database="world_hotels"
    )

    return connection


# TEST DATABASE CONNECTION
@app.route("/")
def home():

    try:
        connection = get_db_connection()

        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM hotels")

        result = cursor.fetchone()

        cursor.close()
        connection.close()

        return f"Database Connected! Total Hotels: {result[0]}"

    except mysql.connector.Error as error:
        return f"Database Connection Error: {error}"


# RUN FLASK APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
