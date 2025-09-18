🚗 TransportHub

TransportHub is a full-featured web application for buying and selling vehicles, parts, and transport services.
It includes user authentication, admin dashboard, order management, payments, and invoice generation.

📌 Features

✅ User Features

Register, login, and manage profile

Browse and search vehicles, parts, and services

Add to cart and checkout with order history

Download PDF invoices for orders

Book services easily

FAQ, Contact, About, Terms & Privacy pages

✅ Admin Features

Admin dashboard with counts of users, listings, parts, and services

Role-based access control

Manage users, parts, and listings

✅ Technical Features

Flask backend with MongoDB database

User authentication with Flask-Login

Secure password hashing with bcrypt

Dark/Light mode toggle with persistent local storage

Modern responsive UI with Bootstrap 5 + custom style.css

Invoice generation in PDF using FPDF

Cart functionality with add/remove items

🛠️ Tech Stack

Frontend

HTML, Jinja2 Templates

CSS (custom style.css)

Bootstrap 5

JavaScript (custom main.js)

Backend

Python Flask

Flask-Login for authentication

Flask-Bcrypt for password hashing

Flask-PyMongo for MongoDB integration

Database

MongoDB (local or cloud via MongoDB Atlas)

Other Tools

FPDF (for invoice PDF generation)

GitHub (for version control & deployment)

📂 Project Structure
transporthub/
│
├── app.py                # Main Flask application
├── requirements.txt      # Dependencies
│
├── templates/            # Jinja2 HTML templates
│   ├── base.html
│   ├── index.html
│   ├── dashboard.html
│   ├── admin.html
│   ├── about.html
│   ├── contact.html
│   ├── faq.html
│   ├── privacy.html
│   ├── terms.html
│   └── ...
│
├── static/
│   ├── css/
│   │   └── style.css     # Custom styling
│   ├── js/
│   │   └── main.js       # Custom JavaScript
│   └── images/           # Placeholder & uploaded images
│
└── README.md             # Project documentation

⚙️ Installation & Setup
1. Clone the repository
   git clone https://github.com/YOUR-USERNAME/transporthub.git
cd transporthub

2. Create a virtual environment
   
  python -m venv venv
source venv/bin/activate   # On Mac/Linux
venv\Scripts\activate      # On Windows

3. Install dependencies
   pip install -r requirements.txt

📦 Dependencies

requirements.txt should include:
Flask
Flask-Login
Flask-Bcrypt
Flask-PyMongo
fpdf

📌 Why these packages?

Flask → Core web framework

Flask-Login → Authentication/session handling

Flask-Bcrypt → Secure password hashing

Flask-PyMongo + pymongo → MongoDB integration

fpdf → Generate invoices in PDF

gunicorn → Production WSGI server (needed for Render/Heroku deployment)

4. Configure MongoDB

Install & run MongoDB locally OR

Create a MongoDB Atlas cluster and copy the connection string.

Update your app.py MongoDB URI:client = MongoClient("mongodb://localhost:27017/transporthub")  
# OR Atlas connection:
# client = MongoClient("mongodb+srv://<username>:<password>@cluster.mongodb.net/transporthub")

5. Run the app
   python app.py.

   The app will be live at:
👉 http://127.0.0.1:5000/

📜 Usage

Register as a new user

Browse vehicles, parts, and services

Add items to cart and checkout

Download your invoice in PDF

If you are an admin, log in and access the Admin Dashboard

🔒 Authentication

Passwords are securely hashed using Flask-Bcrypt

Admin access is restricted to users with role = admin

🎨 UI & Styling

Built with Bootstrap 5 for responsiveness

Custom style.css for enhanced look & dark mode

Dark/Light mode toggle persists across sessions


📝 License

This project is licensed under the MIT License.
   
