# app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import qrcode
import io
import smtplib
from email.message import EmailMessage
import os

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# ---------- Personal Configuration (IMPORTANT: Fill this out!) ----------
# Your UPI Virtual Payment Address (VPA) for payment QR codes
UPI_ID = 'keyurmaniar13022@okhdfcbank'

# Your Gmail account details for sending email receipts
# NOTE: The app password must be a single continuous string without spaces.
# Make sure 2-Step Verification is enabled on your Gmail account.
EMAIL_ADDRESS = 'eventmanagment111@gmail.com'
EMAIL_PASSWORD = 'dmqkkisltsuylmrj'

# ---------- Database Configuration ----------
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///events.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ---------- Database Models ----------
class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(128), nullable=False)
    registrations = db.relationship('Registration', backref='student', lazy=True)

class Admin(db.Model):
    __tablename__ = 'admins'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(128), nullable=False)

class Event(db.Model):
    __tablename__ = 'events'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    date = db.Column(db.String(20), nullable=False)
    charge = db.Column(db.Integer, nullable=False)
    registrations = db.relationship('Registration', backref='event', lazy=True, cascade="all, delete-orphan")

class Registration(db.Model):
    __tablename__ = 'registrations'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    paid = db.Column(db.Boolean, default=False)

# ---------- Database Initialization on startup ----------
with app.app_context():
    db.create_all()

    # Create a default admin user if one doesn't exist
    if not Admin.query.filter_by(username='admin').first():
        hashed_password = generate_password_hash('adminpass')
        default_admin = Admin(username='admin', password=hashed_password)
        db.session.add(default_admin)
        db.session.commit()
        print("Default admin created: username='admin', password='adminpass'")

# ---------- Email Receipt Function ----------
def send_email(to, student_name, event_name, charge):
    """
    Sends an email receipt to the student.
    """
    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:
        print("Email credentials not set. Email receipt will not be sent.")
        return

    msg = EmailMessage()
    msg['Subject'] = 'Event Participation Receipt'
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = to
    msg.set_content(f'Thank you {student_name} for registering for {event_name}.\nAmount Paid: ₹{charge}.')

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
        print(f"Email successfully sent to {to}")
    except Exception as e:
        print(f"Email failed: {e}")

# ---------- Routes ----------
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            session['admin_id'] = admin.id
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid admin credentials")
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    events = Event.query.all()
    event_participants = {}
    for event in events:
        participants = db.session.query(Student.name, Student.email).join(Registration).filter(
            Registration.event_id == event.id,
            Registration.paid == True
        ).all()
        event_participants[event.id] = participants

    return render_template('admin_dashboard.html', events=events, event_participants=event_participants)

@app.route('/add_event', methods=['GET', 'POST'])
def add_event():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        date = request.form['date']
        charge = request.form['charge']
        new_event = Event(name=name, description=description, date=date, charge=charge)
        db.session.add(new_event)
        db.session.commit()
        return redirect(url_for('admin_dashboard'))
    return render_template('add_event.html')

@app.route('/delete_event/<int:event_id>', methods=['POST'])
def delete_event(event_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    event = Event.query.get_or_404(event_id)
    
    # Delete all registrations related to this event first
    Registration.query.filter_by(event_id=event.id).delete()
    
    # Now delete the event itself
    db.session.delete(event)
    db.session.commit()
    
    flash(f"Event '{event.name}' and all its registrations have been deleted.", "success")
    return redirect(url_for('admin_dashboard'))


@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        if Student.query.filter_by(email=email).first():
            flash("Email already registered. Please login or use a different email.")
            return redirect(url_for('student_register'))

        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_student = Student(name=name, email=email, password=hashed_password)
        db.session.add(new_student)
        db.session.commit()
        flash("Registration successful! Please log in.")
        return redirect(url_for('student_login'))
    return render_template('student_register.html')

@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        student = Student.query.filter_by(email=email).first()
        if student and check_password_hash(student.password, password):
            session['student_id'] = student.id
            session['student_name'] = student.name
            session['student_email'] = student.email
            return redirect(url_for('student_dashboard'))
        else:
            flash("Invalid credentials. Try again.")
    return render_template('student_login.html')

@app.route('/student/dashboard')
def student_dashboard():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    events = Event.query.all()
    student_id = session['student_id']
    registered_events = [reg.event_id for reg in Registration.query.filter_by(student_id=student_id).all()]
    return render_template('student_dashboard.html', events=events, registered_events=registered_events)

@app.route('/participate/<int:event_id>', methods=['GET', 'POST'])
def participate(event_id):
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    event = Event.query.get_or_404(event_id)
    student_id = session['student_id']
    
    existing_registration = Registration.query.filter_by(student_id=student_id, event_id=event_id).first()
    if existing_registration:
        flash("You are already registered for this event.")
        return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        # Assuming payment is successful, create a new registration
        new_registration = Registration(student_id=student_id, event_id=event_id, paid=True)
        db.session.add(new_registration)
        db.session.commit()

        student_name = session.get('student_name')
        student_email = session.get('student_email')

        # The send_email function is called here, after successful registration
        send_email(student_email, student_name, event.name, event.charge)

        return redirect(url_for('receipt', event_id=event_id))
    
    return render_template('participate.html', event=event)

@app.route('/receipt/<int:event_id>')
def receipt(event_id):
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    event = Event.query.get(event_id)
    if not event:
        flash("Event not found.")
        return redirect(url_for('student_dashboard'))

    student_name = session.get('student_name')
    
    return render_template('receipt.html', event=event, student_name=student_name)

@app.route('/generate_qrcode/<int:event_id>')
def generate_qrcode(event_id):
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    event = Event.query.get_or_404(event_id)
    
    qr_data = f"upi://pay?pa={UPI_ID}&pn=EventHub&am={event.charge}"
    
    img = qrcode.make(qr_data)
    buf = io.BytesIO()
    img.save(buf)
    buf.seek(0)
    
    return send_file(buf, mimetype='image/png')

@app.route('/student/logout')
def student_logout():
    session.pop('student_id', None)
    session.pop('student_name', None)
    session.pop('student_email', None)
    flash("You have been logged out.")
    return redirect(url_for('student_login'))

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    flash("Admin has been logged out.")
    return redirect(url_for('admin_login'))

if __name__ == '__main__':
    app.run(debug=True)
