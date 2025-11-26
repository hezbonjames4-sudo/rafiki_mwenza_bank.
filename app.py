from flask import Flask, render_template, request, redirect, session, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import datetime

app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bank.db'
db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
    balance = db.Column(db.Float, default=0)

class Loan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    amount = db.Column(db.Float)
    status = db.Column(db.String(50))

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    type = db.Column(db.String(50))
    amount = db.Column(db.Float)
    date = db.Column(db.DateTime, default=datetime.datetime.utcnow)

# Routes
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        if User.query.filter_by(email=email).first():
            flash("Email already exists!", "error")
            return redirect(url_for('register'))
        new_user = User(name=name, email=email, password=password)
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful! Please login.", "success")
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid login credentials!", "error")
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/dashboard', methods=['GET','POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    transactions = Transaction.query.filter_by(user_id=user.id).all()

    if request.method == 'POST':
        action = request.form['action']

        if action in ['deposit', 'withdraw']:
            amount = float(request.form['amount'])
            if action == 'deposit':
                user.balance += amount
                db.session.add(Transaction(user_id=user.id, type='Deposit', amount=amount))
                flash("Deposit successful!", "success")
            elif action == 'withdraw':
                if user.balance >= amount:
                    user.balance -= amount
                    db.session.add(Transaction(user_id=user.id, type='Withdraw', amount=amount))
                    flash("Withdraw successful!", "success")
                else:
                    flash("Insufficient balance!", "error")
                    return redirect(url_for('dashboard'))

        elif action == 'send':
            recipient_email = request.form['recipient_email']
            amount = float(request.form['amount'])
            recipient = User.query.filter_by(email=recipient_email).first()
            if not recipient:
                flash("Recipient not found!", "error")
            elif amount <= 0:
                flash("Invalid amount!", "error")
            elif user.balance < amount:
                flash("Insufficient balance!", "error")
            else:
                user.balance -= amount
                recipient.balance += amount
                db.session.add(Transaction(user_id=user.id, type=f'Sent to {recipient_email}', amount=amount))
                db.session.add(Transaction(user_id=recipient.id, type=f'Received from {user.email}', amount=amount))
                flash(f"Successfully sent KES {amount} to {recipient.name}", "success")

        db.session.commit()
        return redirect(url_for('dashboard'))

    return render_template('dashboard.html', user=user, transactions=transactions)

@app.route('/loan', methods=['GET','POST'])
def loan():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    if request.method == 'POST':
        amount = float(request.form['amount'])
        if amount <= user.balance * 5:
            status = "Approved"
            user.balance += amount
            flash(f"Loan Approved! Amount KES {amount} credited.", "success")
        else:
            status = "Rejected"
            flash("Loan Rejected! Amount exceeds limit.", "error")
        new_loan = Loan(user_id=user.id, amount=amount, status=status)
        db.session.add(new_loan)
        db.session.commit()
        return redirect(url_for('dashboard'))
    return render_template('loan.html', user=user)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)

