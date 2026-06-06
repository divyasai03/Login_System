from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import os

app = Flask(__name__)

# --- FIX: Force an absolute path to prevent duplicate databases ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'flask_project.db')

# Database connection
def get_db_connection():
    # row_factory allows us to access columns by name like user['username']
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row 
    return conn

# Helper function to initialize the database table if it doesn't exist
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_data (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            profile_name TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# 1. Welcome Page
@app.route('/')
def welcome():
    return render_template('welcome.html')

# 2. Registration Page
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        profile_name = request.form['profile_name']

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            # SQLite uses '?' as the placeholder instead of '%s'
            cursor.execute("INSERT INTO user_data (username, password, profile_name) VALUES (?, ?, ?)",
                           (username, password, profile_name))
            conn.commit()
        except sqlite3.IntegrityError:
            # Handles case where username already exists (since it's a Primary Key)
            return "Username already exists!", 400
        finally:
            cursor.close()
            conn.close()

        return redirect(url_for('login'))
    return render_template('register.html')

# 3. Login Page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()
        # SQLite uses '?' as the placeholder
        cursor.execute("SELECT * FROM user_data WHERE username = ?", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
         
        # Because of conn.row_factory = sqlite3.Row, we can access by column names safely
        if user and user['username'] == username and user['password'] == password:
            return render_template("home.html", profile_name=user['profile_name'])
        else:
            return "Invalid credentials", 401
        
    return render_template('login.html')

# 4. Home Page
@app.route('/home')
def home():
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()  # Automatically creates the database/table on startup if missing
    print("==================================================")
    print(f"👉 YOUR FLASK DB IS LOCATED HERE: {DATABASE}")
    print("==================================================")
    app.run(debug=True)