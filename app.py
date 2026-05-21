from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(300))
    role = db.Column(db.String(50), default='employee')


class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200))
    category = db.Column(db.String(100))
    quantity = db.Column(db.Float)
    unit = db.Column(db.String(50))
    min_quantity = db.Column(db.Float)


class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255))
    action = db.Column(db.String(255))
    created_at = db.Column(db.String(255))


class Operation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    material_id = db.Column(db.Integer, db.ForeignKey('material.id'))
    operation_type = db.Column(db.String(50))
    quantity = db.Column(db.Float)
    user = db.Column(db.String(100))
    date = db.Column(db.DateTime, default=datetime.utcnow)


from datetime import datetime


def create_report(title, action):
    report = Report(
        title=title,
        action=action,
        created_at=datetime.now().strftime('%d.%m.%Y %H:%M')
    )

    db.session.add(report)
    db.session.commit()


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/')
@login_required
def dashboard():
    materials = Material.query.all()
    operations = Operation.query.order_by(Operation.date.desc()).limit(10)
    return render_template('dashboard.html', materials=materials, operations=operations)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        existing = User.query.filter_by(username=username).first()
        if existing:
            flash('Пользователь уже существует')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        user = User(
            username=username,
            password=hashed_password
        )

        db.session.add(user)
        db.session.commit()

        flash('Регистрация успешна')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))

        flash('Неверный логин или пароль')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/materials')
@login_required
def materials():
    materials = Material.query.all()
    return render_template('materials.html', materials=materials)


@app.route('/add_material', methods=['GET', 'POST'])
@login_required
def add_material():
    if request.method == 'POST':
        material = Material(
            name=request.form['name'],
            category=request.form['category'],
            quantity=float(request.form['quantity']),
            unit=request.form['unit'],
            min_quantity=float(request.form['min_quantity'])
        )

        db.session.add(material)
        db.session.commit()

        create_report(
            material.name,
            'Добавление материала'
        )

        flash('Материал добавлен')
        return redirect(url_for('materials'))

    return render_template('add_material.html')


@app.route('/issue/<int:id>', methods=['POST'])
@login_required
def issue_material(id):
    material = Material.query.get_or_404(id)

    quantity = float(request.form['quantity'])

    if material.quantity >= quantity:
        material.quantity -= quantity

        operation = Operation(
            material_id=material.id,
            operation_type='Выдача',
            quantity=quantity,
            user=current_user.username
        )

        db.session.add(operation)
        db.session.commit()

        create_report(
            material.name,
            'Выдача материала'
        )

        flash('Материал выдан')
    else:
        flash('Недостаточно материала на складе')

    return redirect(url_for('materials'))


@app.route('/supply/<int:id>', methods=['POST'])
@login_required
def supply_material(id):
    material = Material.query.get_or_404(id)

    quantity = float(request.form['quantity'])

    material.quantity += quantity

    operation = Operation(
        material_id=material.id,
        operation_type='Поступление',
        quantity=quantity,
        user=current_user.username
    )

    db.session.add(operation)
    db.session.commit()

    flash('Поставка добавлена')

    return redirect(url_for('materials'))


@app.route('/reports')
@login_required
def reports():
    reports = Report.query.order_by(Report.id.desc()).all()
    return render_template('reports.html', reports=reports)


@app.route('/delete_material/<int:id>', methods=['POST'])
@login_required
def delete_material(id):
    material = Material.query.get_or_404(id)

    db.session.delete(material)
    db.session.commit()

    flash('Материал удален со склада!')
    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug=True)


@app.route('/delete_report/<int:id>', methods=['POST'])
@login_required
def delete_report(id):
    report = Report.query.get_or_404(id)
    db.session.delete(report)
    db.session.commit()
    flash('Отчет удален!')
    return redirect(url_for('reports'))


class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255))
    action = db.Column(db.String(255))
    created_at = db.Column(db.String(255))


from datetime import datetime


def create_report(title, action):
    report = Report(
        title=title,
        action=action,
        created_at=datetime.now().strftime('%d.%m.%Y %H:%M')
    )

    db.session.add(report)
    db.session.commit()
