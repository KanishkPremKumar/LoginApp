from flask import Flask, render_template, request, redirect, url_for, flash, session, g 
# g is a special object that serves as a global namespace within the context of a single request.
#  It allows you to store and access data that needs to be shared across different functions or modules
#  during the processing of a single HTTP request.
import sqlite3
import re  

app = Flask(__name__)
app.secret_key = 'test'

DATABASE = 'database.db'

# --- Database Helpers ---
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE, check_same_thread=False)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT NOT NULL UNIQUE,
                        email TEXT NOT NULL UNIQUE,
                        password TEXT NOT NULL)''')
        db.commit()

init_db()

# --- Routes ---
@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']        
        db = get_db()
        cursor = db.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))
        user = cursor.fetchone()       
        if user:
            session['user'] = username
            return redirect(url_for('welcome'))
        else:
            flash('Invalid username or password', 'error')
            return redirect(url_for('login'))   
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        # Input Validations
        if len(username) < 3:
            flash('Username must be at least 3 characters long.', 'error')
            return redirect(url_for('register'))
        
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            flash('Invalid email address.', 'error')
            return redirect(url_for('register'))
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return redirect(url_for('register'))
        
        # Store in database
        db = get_db()
        try:
            db.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)', (username, email, password))
            db.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError as e:
            if 'UNIQUE constraint failed' in str(e):
                flash('Username or Email already exists. Please choose another.', 'error')
            else:
                flash('An error occurred. Please try again.', 'error')
            return redirect(url_for('register'))
    
    return render_template('register.html')

@app.route('/welcome')
def welcome():
    if 'user' in session:
        username = session['user']
        db = get_db()
        cursor = db.execute('SELECT email FROM users WHERE username = ?', (username,))
        email = cursor.fetchone()[0]
        return render_template('welcome.html', username=username, email=email)
    else:
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('Logged out successfully', 'info')
    return redirect(url_for('login'))

if __name__ == '__main__':
    # Disable reloader to avoid double connections
    app.run(debug=True, use_reloader=False)
