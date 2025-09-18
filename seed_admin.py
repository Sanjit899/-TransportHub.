from app import db, app
from flask_bcrypt import Bcrypt

bcrypt = Bcrypt(app)  # initialize bcrypt with your Flask app

# Create an admin user if it doesn't exist
if not db.users.find_one({"email": "admin@example.com"}):
    db.users.insert_one({
        "email": "admin@example.com",
        "password": bcrypt.generate_password_hash("admin123").decode("utf-8"),
        "name": "Admin User",
        "role": "admin"
    })
    print("✅ Admin user created: admin@example.com / admin123")
else:
    print("Admin user already exists.")
