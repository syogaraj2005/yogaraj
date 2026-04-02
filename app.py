from flask import Flask, render_template, request, redirect, session, jsonify
import mysql.connector
from flask_bcrypt import Bcrypt
import os
import random

app = Flask(__name__)
app.secret_key = "secret123"
bcrypt = Bcrypt(app)

# ---------------- CONFIGURATION ---------------- #
UPLOAD_FOLDER = "static/uploads"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ---------------- DB CONNECTION ---------------- #
def get_db():
    return mysql.connector.connect(
        host="yamabiko.proxy.rlwy.net",
        user="root",
        password="OuOZvchoeRGHYvTvVLujmPgNnoPRzHzm",
        database="railway",
        port=32083
    )

# ---------------- LOGIN ---------------- #
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if user and bcrypt.check_password_hash(user[3], password):
            session['user'] = user[1]
            session['id'] = user[0]
            return redirect('/home')
        else:
            return "Invalid Login"

    return render_template('login.html')

# ---------------- REGISTER ---------------- #
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = bcrypt.generate_password_hash(
            request.form['password']
        ).decode('utf-8')

        db = get_db()
        cursor = db.cursor()

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        if cursor.fetchone():
            return "Email already exists"

        cursor.execute(
            "INSERT INTO users(name, email, password) VALUES(%s, %s, %s)",
            (username, email, password)
        )
        db.commit()
        return redirect('/')

    return render_template('register.html')

# ---------------- LOGOUT ---------------- #
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ---------------- HOME ---------------- #
@app.route('/home')
def home():
    if 'user' not in session:
        return redirect('/')
    return render_template('home.html', user=session['user'])

# ---------------- DASHBOARD ---------------- #
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) FROM customer")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(amount) FROM customer")
    revenue = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(*) FROM customer WHERE DATE(created_at)=CURDATE()")
    today = cursor.fetchone()[0]

    return render_template(
        'dashboard.html',
        total=total,
        revenue=revenue,
        today=today
    )

# ---------------- CUSTOMERS PAGE ---------------- #
@app.route('/customers')
def customers():
    if 'user' not in session:
        return redirect('/')
    return render_template('customers.html')

# ---------------- SEARCH CUSTOMER ---------------- #
@app.route('/search_customer')
def search_customer():
    q = request.args.get('q', '')

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        SELECT name, mobile, amount, location
        FROM customer
        WHERE name LIKE %s OR mobile LIKE %s OR location LIKE %s
    """, ('%' + q + '%', '%' + q + '%', '%' + q + '%'))

    data = cursor.fetchall()
    return jsonify(data)

# ---------------- ADD CUSTOMER ---------------- #
@app.route('/add_customer', methods=['POST'])
def add_customer():
    data = request.get_json()

    name = data['name']
    mobile = data['mobile']
    amount = data['amount']
    location = data['location']

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "INSERT INTO customer(name, mobile, amount, location) VALUES(%s, %s, %s, %s)",
        (name, mobile, amount, location)
    )
    db.commit()

    return jsonify({"status": "success"})

# ---------------- DELETE CUSTOMER ---------------- #
@app.route('/delete_customer/<mobile>')
def delete_customer(mobile):
    db = get_db()
    cursor = db.cursor()

    cursor.execute("DELETE FROM customer WHERE mobile=%s", (mobile,))
    db.commit()

    return jsonify({"status": "deleted"})

# ---------------- UPDATE CUSTOMER ---------------- #
@app.route('/update_customer', methods=['POST'])
def update_customer():
    data = request.get_json()

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "UPDATE customer SET name=%s, amount=%s, location=%s WHERE mobile=%s",
        (data['name'], data['amount'], data['location'], data['mobile'])
    )
    db.commit()

    return jsonify({"status": "updated"})

# ---------------- TRACKING ---------------- #
@app.route('/tracking')
def tracking():
    if 'user' not in session:
        return redirect('/')
    return render_template('tracking.html')

@app.route('/get_live_location')
def get_live_location():
    lat = 11.3410 + random.uniform(-0.005, 0.005)
    lng = 77.7172 + random.uniform(-0.005, 0.005)

    return jsonify({
        "car_id": "RideX-001",
        "lat": lat,
        "lng": lng,
        "status": "Moving",
        "driver": "Yogaraj"
    })

# ---------------- PROFILE ---------------- #
@app.route('/profile')
def profile():
    if 'user' not in session:
        return redirect('/')

    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE id=%s", (session['id'],))
    user = cursor.fetchone()

    return render_template('profile.html', user=user)

# ---------------- IMAGE UPLOAD ---------------- #
@app.route('/upload', methods=['POST'])
def upload():
    file = request.files['file']
    filename = str(session['id']) + '.png'
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    file.save(path)

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "UPDATE users SET image=%s WHERE id=%s",
        (filename, session['id'])
    )
    db.commit()

    return redirect('/profile')

# ---------------- CHANGE PASSWORD ---------------- #
@app.route('/change_password', methods=['POST'])
def change_password():
    new_password = bcrypt.generate_password_hash(
        request.form['password']
    ).decode('utf-8')

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "UPDATE users SET password=%s WHERE id=%s",
        (new_password, session['id'])
    )
    db.commit()

    return redirect('/profile')

# ---------------- HISTORY ---------------- #
@app.route('/history')
def history():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("SELECT * FROM customer ORDER BY created_at DESC")
    data = cursor.fetchall()

    return render_template('history.html', data=data)

# ---------------- CONTACT ---------------- #
@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/send_message', methods=['POST'])
def send_message():
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "INSERT INTO contact(name, message) VALUES(%s, %s)",
        (request.form['name'], request.form['message'])
    )
    db.commit()

    return redirect('/contact')

# ---------------- RUN APP ---------------- #
if __name__ == '__main__':
    app.run(debug=True) 
