"""
create_admin.py — Run ONCE after schema.sql to create the admin user
Usage: python create_admin.py
"""

from db import get_db_connection
from werkzeug.security import generate_password_hash

conn = get_db_connection()
cursor = conn.cursor()

# Delete old placeholder admin
cursor.execute("DELETE FROM user WHERE email = 'admin@surplus.com'")

# Insert real admin with hashed password
hashed = generate_password_hash('admin123')
cursor.execute(
    "INSERT INTO user (name, email, password, user_role, user_contact) VALUES (%s,%s,%s,%s,%s)",
    ('Admin', 'admin@surplus.com', hashed, 'admin', '0000000000')
)
conn.commit()
conn.close()
print("✅ Admin created: admin@surplus.com | Password: admin123")
