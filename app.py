"""
transport_marketplace_single_file_app.py

Single-file Flask app that bootstraps a full project structure (templates/, static/, .env)
and provides a simple but functional transport marketplace backend using MongoDB (local).

Run this file with Python 3.10+ after installing dependencies (instructions in the chat).
This file WILL create the templates, static assets and a .env file if they don't exist.

Note: This is a starter scaffold. Before deploying to production, secure secrets, switch to a
managed database, use cloud storage for uploads, run behind HTTPS, and add input validation.
"""
from flask import send_file
import io
from fpdf import FPDF
from io import BytesIO
from bson.errors import InvalidId
import re
import os
import uuid
from pathlib import Path
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import (
    Flask, render_template, request, redirect, url_for, flash, send_from_directory,
    jsonify, session
)
from pymongo import MongoClient
from bson.objectid import ObjectId
from dotenv import load_dotenv
from flask_bcrypt import Bcrypt
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user, login_required, current_user
)
from flask import session, flash, redirect, url_for, request
from bson.objectid import ObjectId
# -----------------------------
# Project bootstrap: create folders, templates, static files, .env
# -----------------------------

ROOT = Path(__file__).parent.resolve()
TEMPLATES_DIR = ROOT / 'templates'
STATIC_DIR = ROOT / 'static'
IMAGES_DIR = STATIC_DIR / 'images'
UPLOADS_DIR = STATIC_DIR / 'uploads'
CSS_DIR = STATIC_DIR / 'css'
JS_DIR = STATIC_DIR / 'js'
ENV_FILE = ROOT / '.env'

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'svg'}

BASE_TEMPLATES = {
    'base.html': '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>TransportHub - {% block title %}{% endblock %}</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
  <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
</head>
<body>
<nav class="navbar navbar-expand-lg navbar-light bg-light">
  <div class="container-fluid">
    <a class="navbar-brand" href="{{ url_for('index') }}">TransportHub</a>
    <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#nav" aria-controls="nav" aria-expanded="false">
      <span class="navbar-toggler-icon"></span>
    </button>
    <div class="collapse navbar-collapse" id="nav">
      <ul class="navbar-nav me-auto mb-2 mb-lg-0">
        <li class="nav-item"><a class="nav-link" href="{{ url_for('listings') }}">Vehicles</a></li>
        <li class="nav-item"><a class="nav-link" href="{{ url_for('parts') }}">Parts</a></li>
        <li class="nav-item"><a class="nav-link" href="{{ url_for('services') }}">Services</a></li>
        <li class="nav-item"><a class="nav-link" href="{{ url_for('about') }}">About</a></li>
      </ul>
      <ul class="navbar-nav ms-auto">
        {% if current_user.is_authenticated %}
          <li class="nav-item"><a class="nav-link" href="{{ url_for('dashboard') }}">Dashboard</a></li>
          <li class="nav-item"><a class="nav-link" href="{{ url_for('logout') }}">Logout</a></li>
        {% else %}
          <li class="nav-item"><a class="nav-link" href="{{ url_for('login') }}">Login</a></li>
          <li class="nav-item"><a class="nav-link" href="{{ url_for('register') }}">Register</a></li>
        {% endif %}
      </ul>
    </div>
  </div>
</nav>
<div class="container mt-4">
  {% with messages = get_flashed_messages() %}
    {% if messages %}
      <div class="alert alert-info">{{ messages[0] }}</div>
    {% endif %}
  {% endwith %}
  {% block content %}{% endblock %}
</div>
<footer class="text-center mt-5 mb-3">&copy; {{ now.year }} TransportHub • <a href="{{ url_for('terms') }}">Terms</a> • <a href="{{ url_for('privacy') }}">Privacy</a></footer>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
<script src="{{ url_for('static', filename='js/main.js') }}"></script>
</body>
</html>
''',

    'index.html': '''{% extends 'base.html' %}
{% block title %}Home{% endblock %}
{% block content %}
<div class="row">
  <div class="col-md-8">
    <h2>Find vehicles, parts & services</h2>
    <form method="get" action="{{ url_for('listings') }}" class="d-flex mb-3">
      <input class="form-control me-2" type="search" placeholder="Search (e.g. Honda, truck, tire)" name="q">
      <button class="btn btn-outline-primary" type="submit">Search</button>
    </form>
    <h4>Featured listings</h4>
    <div class="row">
      {% for l in featured %}
      <div class="col-md-6">
        <div class="card mb-3">
          <img src="{{ url_for('static', filename='images/' + (l.image if l.image else 'vehicle-placeholder.svg')) }}" class="card-img-top" style="height:200px;object-fit:cover;">
          <div class="card-body">
            <h5 class="card-title">{{ l.title }}</h5>
            <p class="card-text">{{ l.price }} • {{ l.type }}</p>
            <a href="{{ url_for('listing_detail', lid=str(l._id)) }}" class="btn btn-primary">View</a>
          </div>
        </div>
      </div>
      {% endfor %}
    </div>
  </div>
  <div class="col-md-4">
    <h5>Your quick links</h5>
    <ul class="list-group">
      <li class="list-group-item"><a href="{{ url_for('add_listing') }}">Sell your vehicle</a></li>
      <li class="list-group-item"><a href="{{ url_for('add_part') }}">Sell parts</a></li>
      <li class="list-group-item"><a href="{{ url_for('services') }}">Book a service</a></li>
    </ul>
  </div>
</div>
{% endblock %}
''',

    'login.html': '''{% extends 'base.html' %}
{% block title %}Login{% endblock %}
{% block content %}
<h3>Login</h3>
<form method="post">
  <div class="mb-3"><label>Email</label><input class="form-control" name="email" required></div>
  <div class="mb-3"><label>Password</label><input class="form-control" type="password" name="password" required></div>
  <button class="btn btn-primary" type="submit">Login</button>
</form>
{% endblock %}
''',

    'register.html': '''{% extends 'base.html' %}
{% block title %}Register{% endblock %}
{% block content %}
<h3>Create an account</h3>
<form method="post">
  <div class="mb-3"><label>Name</label><input class="form-control" name="name" required></div>
  <div class="mb-3"><label>Email</label><input class="form-control" name="email" type="email" required></div>
  <div class="mb-3"><label>Password</label><input class="form-control" name="password" type="password" required></div>
  <button class="btn btn-success" type="submit">Register</button>
</form>
{% endblock %}
''',

    'listings.html': '''{% extends 'base.html' %}
{% block title %}Vehicles{% endblock %}
{% block content %}
<h3>Vehicles</h3>
<div class="mb-3"><a class="btn btn-primary" href="{{ url_for('add_listing') }}">Add Listing</a></div>
<div class="row">
{% for l in listings %}
  <div class="col-md-4">
    <div class="card mb-3">
      <img src="{{ url_for('static', filename='images/' + (l.image if l.image else 'vehicle-placeholder.svg')) }}" class="card-img-top" style="height:160px;object-fit:cover;">
      <div class="card-body">
        <h5>{{ l.title }}</h5>
        <p>{{ l.price }}</p>
        <a href="{{ url_for('listing_detail', lid=str(l._id)) }}" class="btn btn-outline-primary">View</a>
      </div>
    </div>
  </div>
{% endfor %}
</div>
{% endblock %}
''',

    'listing_detail.html': '''{% extends 'base.html' %}
{% block title %}{{ listing.title }}{% endblock %}
{% block content %}
<div class="row">
  <div class="col-md-8">
    <img src="{{ url_for('static', filename='images/' + (listing.image if listing.image else 'vehicle-placeholder.svg')) }}" class="img-fluid mb-3">
    <h3>{{ listing.title }}</h3>
    <p><strong>Price:</strong> {{ listing.price }}</p>
    <p><strong>Type:</strong> {{ listing.type }}</p>
    <p>{{ listing.description }}</p>
  </div>
  <div class="col-md-4">
    <div class="card p-3">
      <h5>Seller</h5>
      <p>{{ seller.name if seller else 'Private Seller' }}</p>
      <a href="mailto:{{ seller.email if seller else '' }}" class="btn btn-primary">Contact</a>
    </div>
  </div>
</div>
{% endblock %}
''',

    'add_listing.html': '''{% extends 'base.html' %}
{% block title %}Add Listing{% endblock %}
{% block content %}
<h3>Add a vehicle</h3>
<form method="post" enctype="multipart/form-data">
  <div class="mb-3"><label>Title</label><input class="form-control" name="title" required></div>
  <div class="mb-3"><label>Type (Car/Bike/Truck)</label><input class="form-control" name="type"></div>
  <div class="mb-3"><label>Price</label><input class="form-control" name="price"></div>
  <div class="mb-3"><label>Description</label><textarea class="form-control" name="description"></textarea></div>
  <div class="mb-3"><label>Image</label><input class="form-control" type="file" name="image"></div>
  <button class="btn btn-success" type="submit">Publish</button>
</form>
{% endblock %}
''',

    'parts.html': '''{% extends 'base.html' %}
{% block title %}Parts & Accessories{% endblock %}
{% block content %}
<h3>Parts & Accessories</h3>
<div class="mb-3"><a class="btn btn-primary" href="{{ url_for('add_part') }}">Sell a part</a></div>
<div class="row">
{% for p in parts %}
  <div class="col-md-4">
    <div class="card mb-3">
      <img src="{{ url_for('static', filename='images/' + (p.image if p.image else 'part-placeholder.svg')) }}" class="card-img-top" style="height:160px;object-fit:cover;">
      <div class="card-body">
        <h5>{{ p.title }}</h5>
        <p>{{ p.price }}</p>
        <a href="{{ url_for('part_detail', pid=str(p._id)) }}" class="btn btn-outline-primary">View</a>
      </div>
    </div>
  </div>
{% endfor %}
</div>
{% endblock %}
''',

    'add_part.html': '''{% extends 'base.html' %}
{% block title %}Add Part{% endblock %}
{% block content %}
<h3>Sell a part</h3>
<form method="post" enctype="multipart/form-data">
  <div class="mb-3"><label>Title</label><input class="form-control" name="title" required></div>
  <div class="mb-3"><label>Price</label><input class="form-control" name="price"></div>
  <div class="mb-3"><label>Description</label><textarea class="form-control" name="description"></textarea></div>
  <div class="mb-3"><label>Image</label><input class="form-control" type="file" name="image"></div>
  <button class="btn btn-success" type="submit">Publish Part</button>
</form>
{% endblock %}
''',

    'part_detail.html': '''{% extends 'base.html' %}
{% block title %}{{ part.title }}{% endblock %}
{% block content %}
<div class="row">
  <div class="col-md-8">
    <img src="{{ url_for('static', filename='images/' + (part.image if part.image else 'part-placeholder.svg')) }}" class="img-fluid mb-3">
    <h3>{{ part.title }}</h3>
    <p><strong>Price:</strong> {{ part.price }}</p>
    <p>{{ part.description }}</p>
  </div>
  <div class="col-md-4">
    <div class="card p-3">
      <h5>Seller</h5>
      <p>{{ seller.name if seller else 'Vendor' }}</p>
      <form method="post" action="{{ url_for('add_to_cart', pid=str(part._id)) }}">
        <button class="btn btn-primary">Add to Cart</button>
      </form>
    </div>
  </div>
</div>
{% endblock %}
''',

    'services.html': '''{% extends 'base.html' %}
{% block title %}Services{% endblock %}
{% block content %}
<h3>Transport Services</h3>
<div class="row">
{% for s in services %}
  <div class="col-md-4">
    <div class="card mb-3">
      <div class="card-body">
        <h5>{{ s.title }}</h5>
        <p>{{ s.short }}</p>
        <a class="btn btn-outline-primary" href="{{ url_for('book_service', sid=str(s._id)) }}">Book</a>
        <a class="btn btn-link" href="{{ url_for('service_provider', pid=str(s._id)) }}">Provider</a>
      </div>
    </div>
  </div>
{% endfor %}
</div>
{% endblock %}
''',

    'book_service.html': '''{% extends 'base.html' %}
{% block title %}Book Service{% endblock %}
{% block content %}
<h3>Book: {{ service.title }}</h3>
<form method="post">
  <div class="mb-3"><label>Date</label><input class="form-control" name="date" type="date" required></div>
  <div class="mb-3"><label>Notes</label><textarea class="form-control" name="notes"></textarea></div>
  <button class="btn btn-success">Confirm Booking</button>
</form>
{% endblock %}
''',

    'dashboard.html': '''{% extends 'base.html' %}
{% block title %}Dashboard{% endblock %}
{% block content %}
<h3>Welcome, {{ user.name }}</h3>
<div class="row">
  <div class="col-md-4">
    <h5>Your Listings</h5>
    <ul class="list-group">
      {% for l in listings %}
        <li class="list-group-item">{{ l.title }} - <a href="{{ url_for('listing_detail', lid=str(l._id)) }}">View</a></li>
      {% endfor %}
    </ul>
  </div>
  <div class="col-md-4">
    <h5>Your Orders</h5>
    <ul class="list-group">
      {% for o in orders %}
        <li class="list-group-item">Order #{{ o._id }} - {{ o.status }}</li>
      {% endfor %}
    </ul>
  </div>
</div>
{% endblock %}
''',

    'admin.html': '''{% extends 'base.html' %}
{% block title %}Admin{% endblock %}
{% block content %}
<h3>Admin Dashboard</h3>
<p>Users: {{ counts.users }} | Listings: {{ counts.listings }} | Parts: {{ counts.parts }} | Services: {{ counts.services }}</p>
{% endblock %}
''',

    'about.html': '''{% extends 'base.html' %}
{% block title %}About{% endblock %}
{% block content %}
<h3>About TransportHub</h3>
<p>A marketplace for vehicles, parts and transport services.</p>
{% endblock %}
''',

    'contact.html': '''{% extends 'base.html' %}
{% block title %}Contact{% endblock %}
{% block content %}
<h3>Contact</h3>
<form method="post">
  <div class="mb-3"><label>Email</label><input class="form-control" name="email"></div>
  <div class="mb-3"><label>Message</label><textarea class="form-control" name="message"></textarea></div>
  <button class="btn btn-primary">Send</button>
</form>
{% endblock %}
''',

    'faq.html': '''{% extends 'base.html' %}
{% block title %}FAQ{% endblock %}
{% block content %}
<h3>FAQ</h3>
<p>Common questions and answers go here.</p>
{% endblock %}
''',

    'terms.html': '''{% extends 'base.html' %}
{% block title %}Terms{% endblock %}
{% block content %}
<h3>Terms & Conditions</h3>
<p>Use responsibly.</p>
{% endblock %}
''',

    'privacy.html': '''{% extends 'base.html' %}
{% block title %}Privacy{% endblock %}
{% block content %}
<h3>Privacy Policy</h3>
<p>We respect your privacy.</p>
{% endblock %}
''',

    '404.html': '''{% extends 'base.html' %}
{% block title %}Not found{% endblock %}
{% block content %}
<h3>Page not found</h3>
{% endblock %}
''',
}

STATIC_FILES = {
    'css/style.css': 'body { padding-bottom: 40px; } .card img { border-radius: 6px; }',
    'js/main.js': 'console.log("TransportHub ready");',
    'images/vehicle-placeholder.svg': '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400"><rect width="100%" height="100%" fill="#e9ecef"></rect><text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" fill="#6c757d" font-size="24">Vehicle image</text></svg>',
    'images/part-placeholder.svg': '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300"><rect width="100%" height="100%" fill="#f8f9fa"></rect><text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" fill="#6c757d" font-size="18">Part image</text></svg>',
}


def ensure_structure():
    """Create required folders and files if they don't already exist."""
    TEMPLATES_DIR.mkdir(exist_ok=True)
    STATIC_DIR.mkdir(exist_ok=True)
    IMAGES_DIR.mkdir(exist_ok=True)
    UPLOADS_DIR.mkdir(exist_ok=True)
    CSS_DIR.mkdir(exist_ok=True)
    JS_DIR.mkdir(exist_ok=True)

    # Templates
    for name, content in BASE_TEMPLATES.items():
        p = TEMPLATES_DIR / name
        if not p.exists():
            p.write_text(content, encoding='utf-8')

    # Static files
    for rel, content in STATIC_FILES.items():
        p = STATIC_DIR / Path(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            p.write_text(content, encoding='utf-8')

    # .env
    if not ENV_FILE.exists():
        default_env = (
            'MONGO_URI=mongodb://localhost:27017/transport_app\n'
            'SECRET_KEY=change_this_secret_to_a_random_value\n'
            'FLASK_ENV=development\n'
        )
        ENV_FILE.write_text(default_env, encoding='utf-8')


# Create files before Flask loads templates
ensure_structure()

# -----------------------------
# Flask app + MongoDB
# -----------------------------

load_dotenv(dotenv_path=str(ENV_FILE))

app = Flask(__name__, static_folder=str(STATIC_DIR), template_folder=str(TEMPLATES_DIR))
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev_secret')
app.config['UPLOAD_FOLDER'] = str(UPLOADS_DIR)

bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# MongoDB connection
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/transport_app')
client = MongoClient(MONGO_URI)
# If your MONGO_URI contains the DB name, you can get default_db; otherwise use below name
DB_NAME = 'transport_app'
db = client[DB_NAME]

# Create text index for listings (needed for search)
db.listings.create_index([("title", "text"), ("description", "text")])

# --- Add this block below ---
from werkzeug.security import generate_password_hash

# Create an admin user if it doesn't exist
if not db.users.find_one({"email": "admin@example.com"}):
    db.users.insert_one({
        "email": "admin@example.com",
        "password": generate_password_hash("admin123"),  # store hashed password
        "name": "Admin User",
        "role": "admin"
    })
    print("✅ Admin user created: admin@example.com / admin123")
# -----------------------------
# User loader and utilities
# -----------------------------

class User(UserMixin):
    def __init__(self, user_doc):
        self.user = user_doc
        self.id = str(user_doc.get('_id'))

    @property
    def name(self):
        return self.user.get('name')

    @property
    def email(self):
        return self.user.get('email')

    @property
    def role(self):
        return self.user.get('role', 'user')


@login_manager.user_loader
def load_user(user_id):
    try:
        doc = db.users.find_one({'_id': ObjectId(user_id)})
        if doc:
            return User(doc)
    except Exception:
        return None


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_upload(file_storage):
    if not file_storage:
        return None
    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    unique = f"{uuid.uuid4().hex[:12]}.{ext}" if ext else uuid.uuid4().hex
    dest = Path(app.config['UPLOAD_FOLDER']) / unique
    file_storage.save(dest)
    # Store only filename for serving via static/images if desired, we'll copy to static/images for demo
    # For simplicity, copy into static/images as well
    dest_copy = IMAGES_DIR / unique
    try:
        dest.rename(dest_copy)
        return unique
    except Exception:
        try:
            # fallback: write binary
            with open(dest, 'rb') as r, open(dest_copy, 'wb') as w:
                w.write(r.read())
            dest.unlink(missing_ok=True)
            return unique
        except Exception:
            return None


# -----------------------------
# Sample seed data helper
# -----------------------------

def seed_sample_data():
    # Insert a default admin and some sample listings if collections empty
    if db.users.count_documents({}) == 0:
        admin_pw = bcrypt.generate_password_hash('admin123').decode('utf-8')
        db.users.insert_one({'name': 'Admin', 'email': 'admin@example.com', 'password': admin_pw, 'role': 'admin', 'created_at': datetime.utcnow()})
    if db.listings.count_documents({}) == 0:
        db.listings.insert_many([
            {'title': '2015 Honda City', 'type': 'Car', 'price': '₹5,50,000', 'description': 'Well maintained.', 'image': 'vehicle-placeholder.svg', 'user_id': None, 'created_at': datetime.utcnow()},
            {'title': 'Bajaj Pulsar 150', 'type': 'Bike', 'price': '₹65,000', 'description': 'Single owner.', 'image': 'vehicle-placeholder.svg', 'user_id': None, 'created_at': datetime.utcnow()},
        ])
    if db.parts.count_documents({}) == 0:
        db.parts.insert_one({'title': 'Alloy Wheel 15"', 'price': '₹4,000', 'description': 'Used but in good condition', 'image': 'part-placeholder.svg', 'user_id': None, 'created_at': datetime.utcnow()})
    if db.services.count_documents({}) == 0:
        db.services.insert_many([
            {'title': 'Full Car Service', 'short': 'Oil change, filter, basic check', 'details': '2-3 hours', 'price': '₹2,500', 'created_at': datetime.utcnow()},
            {'title': 'Tire Replacement', 'short': 'Fitting & balancing', 'details': '1 hour', 'price': '₹800', 'created_at': datetime.utcnow()},
        ])

seed_sample_data()

# -----------------------------
# Routes
# -----------------------------

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}


@app.route('/')
def index():
    featured = list(db.listings.find().limit(6))
    return render_template('index.html', featured=featured)


# Authentication
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        if db.users.find_one({'email': email}):
            flash('Email already registered')
            return redirect(url_for('register'))
        pw_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        user_id = db.users.insert_one({'name': name, 'email': email, 'password': pw_hash, 'role': 'user', 'created_at': datetime.utcnow()}).inserted_id
        user_doc = db.users.find_one({'_id': user_id})
        login_user(User(user_doc))
        flash('Welcome! Your account was created.')
        return redirect(url_for('dashboard'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = db.users.find_one({'email': email})
        if not user:
            flash('Invalid credentials')
            return redirect(url_for('login'))
        if not bcrypt.check_password_hash(user['password'], password):
            flash('Invalid credentials')
            return redirect(url_for('login'))
        login_user(User(user))
        flash('Logged in')
        return redirect(url_for('dashboard'))
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out')
    return redirect(url_for('index'))


# Listings
@app.route('/listings')
def listings():
    q = request.args.get('q')
    query = {}
    if q:
        query['$text'] = {'$search': q}
    docs = list(db.listings.find(query))
    return render_template('listings.html', listings=docs)


@app.route('/listing/<lid>')
def listing_detail(lid):
    try:
        listing = db.listings.find_one({'_id': ObjectId(lid)})
    except Exception:
        listing = None
    if not listing:
        return render_template('404.html'), 404
    seller = None
    if listing.get('user_id'):
        seller = db.users.find_one({'_id': ObjectId(listing['user_id'])})
    return render_template('listing_detail.html', listing=listing, seller=seller)


@app.route('/add-listing', methods=['GET', 'POST'])
@login_required
def add_listing():
    if request.method == 'POST':
        title = request.form.get('title')
        ltype = request.form.get('type')
        price = request.form.get('price')
        desc = request.form.get('description')
        image = request.files.get('image')
        img_name = save_upload(image) if image and allowed_file(image.filename) else 'vehicle-placeholder.svg'
        doc = {
            'title': title,
            'type': ltype,
            'price': price,
            'description': desc,
            'image': img_name,
            'user_id': ObjectId(current_user.id),
            'created_at': datetime.utcnow()
        }
        db.listings.insert_one(doc)
        flash('Listing created')
        return redirect(url_for('listings'))
    return render_template('add_listing.html')


# Parts
@app.route('/parts')
def parts():
    docs = list(db.parts.find())
    return render_template('parts.html', parts=docs)


@app.route('/part/<pid>')
def part_detail(pid):
    try:
        part = db.parts.find_one({'_id': ObjectId(pid)})
    except Exception:
        part = None
    if not part:
        return render_template('404.html'), 404
    seller = None
    if part.get('user_id'):
        seller = db.users.find_one({'_id': ObjectId(part['user_id'])})
    return render_template('part_detail.html', part=part, seller=seller)


@app.route('/add-part', methods=['GET', 'POST'])
@login_required
def add_part():
    if request.method == 'POST':
        title = request.form.get('title')
        price = request.form.get('price')
        desc = request.form.get('description')
        image = request.files.get('image')
        img_name = save_upload(image) if image and allowed_file(image.filename) else 'part-placeholder.svg'
        doc = {
            'title': title,
            'price': price,
            'description': desc,
            'image': img_name,
            'user_id': ObjectId(current_user.id),
            'created_at': datetime.utcnow()
        }
        db.parts.insert_one(doc)
        flash('Part published')
        return redirect(url_for('parts'))
    return render_template('add_part.html')


# Cart & Orders (session-backed cart for demo)

# Display cart
@app.route('/cart')
@login_required
def cart():
    cart = session.get('cart', {})
    return render_template('cart.html', cart=cart)

# Add to cart
@app.route('/add-to-cart/<pid>', methods=['POST'])
@login_required
def add_to_cart(pid):
    part = db.parts.find_one({'_id': ObjectId(pid)})
    if not part:
        flash('Part not found.', 'danger')
        return redirect(url_for('cart'))

    # Ensure cart is always a dict
    cart = session.get('cart', {})
    if not isinstance(cart, dict):
        cart = {}

    # Clean price
    raw_price = str(part.get('price', '0'))
    clean_price = float(re.sub(r'[^\d.]', '', raw_price)) if raw_price else 0.0

    # Add or increment quantity
    if pid in cart:
        cart[pid]['quantity'] += 1
    else:
        cart[pid] = {
            'title': part.get('title', 'Unknown'),
            'price': clean_price,
            'quantity': 1
        }

    session['cart'] = cart
    flash(f"{part.get('title', 'Item')} added to cart.", 'success')
    return redirect(url_for('cart'))

# Update cart quantities
@app.route('/update-cart', methods=['POST'])
@login_required
def update_cart():
    cart = session.get('cart', {})
    quantities = request.form.getlist('quantities')
    
    # request.form.getlist does not give dictionary directly, so use request.form.to_dict(flat=False)
    quantities_dict = {key.split('[')[1][:-1]: val[0] for key, val in request.form.to_dict(flat=False).items() if key.startswith('quantities')}
    
    for pid, qty in quantities_dict.items():
        if pid in cart:
            try:
                cart[pid]['quantity'] = max(1, int(qty))
            except ValueError:
                pass

    session['cart'] = cart
    flash('Cart updated successfully', 'success')
    return redirect(url_for('cart'))

# Remove an item from cart
@app.route('/remove-from-cart/<pid>')
@login_required
def remove_from_cart(pid):
    cart = session.get('cart', {})
    if pid in cart:
        del cart[pid]
        session['cart'] = cart
        flash('Item removed from cart', 'success')
    return redirect(url_for('cart'))

# Clear the cart
@app.route('/clear-cart')
@login_required
def clear_cart():
    session['cart'] = {}
    flash('Cart cleared', 'success')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['POST', 'GET'])
@login_required
def checkout():
    if request.method == 'POST':
        cart = session.get('cart', {})
        if not cart:
            flash("Cart is empty")
            return redirect(url_for('cart'))

        order = {
            'user_id': ObjectId(current_user.id),
            'parts': [{ 'pid': pid, 'title': item['title'], 'price': item['price'], 'quantity': item['quantity']} for pid, item in cart.items()],
            'status': 'placed',
            'created_at': datetime.utcnow()
        }
        db.orders.insert_one(order)
        session['cart'] = {}
        flash('Order placed (simulated)')
        return redirect(url_for('dashboard'))

    return render_template('checkout.html')




# Services
@app.route('/services')
def services():
    docs = list(db.services.find())
    return render_template('services.html', services=docs)


@app.route('/service/<sid>/book', methods=['GET', 'POST'])
@login_required
def book_service(sid):
    try:
        service = db.services.find_one({'_id': ObjectId(sid)})
    except Exception:
        service = None
    if not service:
        return render_template('404.html'), 404
    if request.method == 'POST':
        date = request.form.get('date')
        notes = request.form.get('notes')
        booking = {
            'service_id': ObjectId(sid),
            'user_id': ObjectId(current_user.id),
            'date': date,
            'notes': notes,
            'status': 'booked',
            'created_at': datetime.utcnow()
        }
        db.bookings.insert_one(booking)
        flash('Service booked')
        return redirect(url_for('dashboard'))
    return render_template('book_service.html', service=service)

# View service provider info
@app.route('/provider/<pid>')
def service_provider(pid):
    try:
        provider = db.services.find_one({'_id': ObjectId(pid)})
    except Exception:
        provider = None

    return render_template(
        'service_provider.html',
        provider=provider
    ) if provider else render_template('404.html'), 404

# Dashboard
@app.route('/dashboard')
@login_required
def dashboard():
    user_doc = db.users.find_one({'_id': ObjectId(current_user.id)})
    listings = list(db.listings.find({'user_id': ObjectId(current_user.id)}))
    orders = list(db.orders.find({'user_id': ObjectId(current_user.id)})) if 'orders' in db.list_collection_names() else []
    return render_template('dashboard.html', user=user_doc, listings=listings, orders=orders)


# Admin
@app.route('/admin')
@login_required
def admin():
    user_doc = db.users.find_one({'_id': ObjectId(current_user.id)})
    if not user_doc or user_doc.get('role') != 'admin':
        flash('Admin access required')
        return redirect(url_for('index'))
    counts = {
        'users': db.users.count_documents({}),
        'listings': db.listings.count_documents({}),
        'parts': db.parts.count_documents({}),
        'services': db.services.count_documents({}),
    }
    return render_template('admin.html', counts=counts)


# Static helper routes (uploads)
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# Simple APIs
@app.route('/api/listings')
def api_listings():
    docs = list(db.listings.find())
    for d in docs:
        d['_id'] = str(d['_id'])
    return jsonify(docs)


# Pages that were scaffolded but have very simple handlers
@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        db.messages.insert_one({'email': request.form.get('email'), 'message': request.form.get('message'), 'created_at': datetime.utcnow()})
        flash('Message received')
        return redirect(url_for('contact'))
    return render_template('contact.html')


@app.route('/faq')
def faq():
    return render_template('faq.html')


@app.route('/terms')
def terms():
    return render_template('terms.html')


@app.route('/privacy')
def privacy():
    return render_template('privacy.html')


# Error handlers
@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404

@app.route('/bookings')
@login_required
def bookings():
    user_bookings = list(db.bookings.find({'user_id': ObjectId(current_user.id)}))

    bookings_list = []
    for b in user_bookings:
        service = db.services.find_one({'_id': ObjectId(b['service_id'])})
        
        # Handle created_at safely
        created_at_val = b.get('created_at', '')
        if isinstance(created_at_val, datetime):
            created_at_str = created_at_val.strftime('%Y-%m-%d %H:%M:%S')
        else:
            created_at_str = str(created_at_val)  # string or empty

        bookings_list.append({
            '_id': str(b['_id']),
            'service_name': service['title'] if service else 'Unknown',
            'date': b.get('date', ''),
            'notes': b.get('notes', ''),
            'status': b.get('status', 'booked'),
            'created_at': created_at_str
        })

    return render_template('bookings.html', bookings=bookings_list)


# Cancel booking route
@app.route('/cancel-booking/<booking_id>')
@login_required
def cancel_booking(booking_id):
    booking = db.bookings.find_one({'_id': ObjectId(booking_id), 'user_id': ObjectId(current_user.id)})
    if booking and booking.get('status') == 'booked':
        db.bookings.update_one({'_id': ObjectId(booking_id)}, {'$set': {'status': 'cancelled'}})
        flash('Booking cancelled successfully.', 'success')
    else:
        flash('Booking cannot be cancelled.', 'danger')
    return redirect(url_for('bookings'))
    

@app.route('/payments')
@login_required
def payments():
    # Fetch orders for the current user
    orders = list(db.orders.find({'user_id': ObjectId(current_user.id)}))

    for order in orders:
        parts = []
        total_amount = 0
        for pid in order.get('parts', []):
            try:
                part = db.parts.find_one({'_id': ObjectId(pid)})
                if part:
                    price_str = str(part.get('price', '0')).replace('₹', '').replace(',', '')
                    price = float(price_str)
                    parts.append({
                        'title': part['title'],
                        'price': price
                    })
                    total_amount += price
            except Exception:
                continue
        order['parts'] = parts
        order['total_amount'] = total_amount
        order['_id'] = str(order['_id'])
        if 'status' not in order:
            order['status'] = 'placed'
        # Keep created_at as string for template
        if 'created_at' in order:
            if not isinstance(order['created_at'], str):
                order['created_at'] = order['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        else:
            order['created_at'] = 'N/A'

    return render_template('payments.html', orders=orders)


# Simulate payment
@app.route('/pay-order/<order_id>')
@login_required
def pay_order(order_id):
    db.orders.update_one(
        {'_id': ObjectId(order_id), 'user_id': ObjectId(current_user.id)},
        {'$set': {'status': 'paid'}}
    )
    flash('Order marked as paid (simulated).')
    return redirect(url_for('payments'))


# Download invoice as PDF

@app.route('/download-invoice/<order_id>')
@login_required
def download_invoice(order_id):
    # Validate order_id
    try:
        order_oid = ObjectId(order_id)
    except InvalidId:
        flash("Invalid order ID.")
        return redirect(url_for('cart'))

    # Fetch order for current user
    order = db.orders.find_one({'_id': order_oid, 'user_id': ObjectId(current_user.id)})
    if not order:
        flash('Order not found.')
        return redirect(url_for('cart'))

    # Create PDF invoice
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, f"Invoice - Order {order_id}", ln=True, align='C')
    pdf.ln(10)

    pdf.set_font("Arial", "", 12)
    total = 0.0

    parts = order.get('parts', [])
    if not parts:
        pdf.cell(0, 8, "No parts in this order.", ln=True)
    else:
        for pid in parts:
            try:
                part_oid = ObjectId(pid)
            except InvalidId:
                continue  # skip invalid part IDs

            part = db.parts.find_one({'_id': part_oid})
            if part:
                price_str = str(part.get('price', '0')).replace('₹', '').replace(',', '')
                try:
                    price = float(price_str)
                except ValueError:
                    price = 0.0

                pdf.cell(0, 8, f"{part['title']}: Rs.{price:.2f}", ln=True)
                total += price

    pdf.ln(5)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, f"Total Amount: Rs.{total:.2f}", ln=True)

    # Generate PDF bytes
    pdf_bytes = pdf.output(dest='S').encode('latin1')
    pdf_buffer = BytesIO(pdf_bytes)

    return send_file(pdf_buffer, download_name=f"Invoice_{order_id}.pdf", as_attachment=True)
# -----------------------------
# Run app
# -----------------------------

if __name__ == '__main__':
    print('\nStarting TransportHub scaffold...')
    print('Templates created at: ', TEMPLATES_DIR)
    print('Static assets created at: ', STATIC_DIR)
    print('.env file created at: ', ENV_FILE)
    print('\nMake sure MongoDB is running locally and the MONGO_URI in .env is correct.')
    app.run(host='0.0.0.0', port=5000, debug=True)
