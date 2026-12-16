from flask import Flask
import os
import psycopg2

host = os.getenv("DB_HOST")

app = Flask(__name__)
def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD")
    )

@app.route("/")
def home():
    return "Docker Backend is running!"

@app.route("/users")
def users():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT id, name FROM users;")
    rows = cur.fetchall()

    cur.close()
    conn.close()

    return {"users": [
        {"id": row[0], "name": row[1]}
        for row in rows
    ]}
