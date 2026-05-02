# ============================================
# helpers.py — ALL BACKEND LOGIC FUNCTIONS
# Member 3 (Backend Logic) owns this file
# app.py calls these functions — never writes DB logic directly
# ============================================

from db import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash


# ──────────────────────────────────────────
# AUTH FUNCTIONS
# ──────────────────────────────────────────

def authenticate_user(email, password):
    """
    Checks email + password against DB.
    Returns user dict if valid, None if invalid.
    """
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM user WHERE email = %s", (email,))
        user = cursor.fetchone()
        if user and check_password_hash(user['password'], password):
            return user
        return None
    finally:
        conn.close()


def register_user(data):
    """
    Inserts a new user into the user table.
    data = { name, email, password, role, user_contact, address }
    Returns True on success, False on failure (e.g. duplicate email).
    """
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        hashed_pw = generate_password_hash(data['password'])
        cursor.execute(
            """INSERT INTO user (name, email, password, user_role, user_contact, address)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (data['name'], data['email'], hashed_pw,
             data['role'], data.get('user_contact', ''), data.get('address', ''))
        )
        user_id = cursor.lastrowid

        # If registering as provider, create food_provider record
        if data['role'] == 'provider':
            cursor.execute(
                """INSERT INTO food_provider (user_id, business_name, location, type)
                   VALUES (%s, %s, %s, %s)""",
                (user_id, data.get('business_name', ''),
                 data.get('location', ''), data.get('provider_type', 'restaurant'))
            )
        conn.commit()
        return True
    except Exception as e:
        print(f"[REGISTER ERROR] {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Returns user dict by user_id."""
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM user WHERE user_id = %s", (user_id,))
        return cursor.fetchone()
    finally:
        conn.close()


# ──────────────────────────────────────────
# FOOD FUNCTIONS
# ──────────────────────────────────────────

def get_all_food(search=None, category=None):
    """
    Returns list of all approved + available food items.
    Optional: search by name, filter by category.
    Joins with food_provider for business_name.
    """
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT f.*, fp.business_name, fp.location AS provider_location
            FROM food f
            JOIN food_provider fp ON f.provider_id = fp.provider_id
            WHERE f.is_available = TRUE AND f.is_approved = TRUE
        """
        params = []
        if search:
            query += " AND f.food_name LIKE %s"
            params.append(f"%{search}%")
        if category and category != 'all':
            query += " AND f.food_category = %s"
            params.append(category)
        query += " ORDER BY f.created_at DESC"
        cursor.execute(query, params)
        return cursor.fetchall()
    finally:
        conn.close()


def get_food_by_id(food_id):
    """Returns single food item dict by food_id."""
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT f.*, fp.business_name, fp.location AS provider_location
            FROM food f
            JOIN food_provider fp ON f.provider_id = fp.provider_id
            WHERE f.food_id = %s
        """, (food_id,))
        return cursor.fetchone()
    finally:
        conn.close()


def add_food_item(provider_id, data):
    """
    Inserts new food item (pending admin approval).
    data = { food_name, food_category, quantity, food_price, expiry_time, img_url }
    Returns True on success.
    """
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO food (provider_id, food_name, food_category, quantity,
               food_price, expiry_time, img_url, is_approved)
               VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE)""",
            (provider_id, data['food_name'], data['food_category'],
             data['quantity'], data.get('food_price', 0),
             data.get('expiry_time'), data.get('img_url', ''))
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"[ADD FOOD ERROR] {e}")
        return False
    finally:
        conn.close()


def get_provider_id_by_user(user_id):
    """Returns provider_id for a given user_id."""
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT provider_id FROM food_provider WHERE user_id = %s", (user_id,))
        result = cursor.fetchone()
        return result['provider_id'] if result else None
    finally:
        conn.close()


def get_provider_foods(provider_id):
    """Returns all food items added by a specific provider."""
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM food WHERE provider_id = %s ORDER BY created_at DESC", (provider_id,))
        return cursor.fetchall()
    finally:
        conn.close()


# ──────────────────────────────────────────
# BOOKING / ORDER FUNCTIONS
# ──────────────────────────────────────────

def book_food(user_id, food_id, quantity=1):
    """
    Creates an order for a food item.
    Reduces food quantity.
    Returns order_id on success, None on failure.
    """
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        # Check availability
        cursor.execute("SELECT * FROM food WHERE food_id = %s AND is_available = TRUE", (food_id,))
        food = cursor.fetchone()
        if not food or food['quantity'] < quantity:
            return None

        total = float(food['food_price']) * quantity
        cursor2 = conn.cursor()
        cursor2.execute(
            """INSERT INTO `order` (user_id, food_id, o_quantity, total_price, order_type)
               VALUES (%s, %s, %s, %s, %s)""",
            (user_id, food_id, quantity, total,
             'free' if food['food_price'] == 0 else 'buy')
        )
        order_id = cursor2.lastrowid

        # Update quantity
        new_qty = food['quantity'] - quantity
        cursor2.execute(
            "UPDATE food SET quantity = %s, is_available = %s WHERE food_id = %s",
            (new_qty, new_qty > 0, food_id)
        )
        conn.commit()
        return order_id
    except Exception as e:
        print(f"[BOOK FOOD ERROR] {e}")
        conn.rollback()
        return None
    finally:
        conn.close()


def get_user_orders(user_id):
    """Returns all orders placed by a user."""
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT o.*, f.food_name, f.img_url, fp.business_name
            FROM `order` o
            JOIN food f ON o.food_id = f.food_id
            JOIN food_provider fp ON f.provider_id = fp.provider_id
            WHERE o.user_id = %s ORDER BY o.created_at DESC
        """, (user_id,))
        return cursor.fetchall()
    finally:
        conn.close()


# ──────────────────────────────────────────
# DONATION FUNCTIONS
# ──────────────────────────────────────────

def request_donation(user_id, food_id=None, message=''):
    """
    NGO submits a donation request.
    Returns True on success.
    """
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO donation (user_id, food_id, message) VALUES (%s, %s, %s)",
            (user_id, food_id, message)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"[DONATION ERROR] {e}")
        return False
    finally:
        conn.close()


def get_donations():
    """Returns all donation requests (for admin)."""
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT d.*, u.name AS ngo_name, u.email, f.food_name
            FROM donation d
            JOIN user u ON d.user_id = u.user_id
            LEFT JOIN food f ON d.food_id = f.food_id
            ORDER BY d.created_at DESC
        """)
        return cursor.fetchall()
    finally:
        conn.close()


def get_ngo_donations(user_id):
    """Returns donation requests submitted by a specific NGO."""
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT d.*, f.food_name
            FROM donation d
            LEFT JOIN food f ON d.food_id = f.food_id
            WHERE d.user_id = %s ORDER BY d.created_at DESC
        """, (user_id,))
        return cursor.fetchall()
    finally:
        conn.close()


def update_donation_status(donation_id, status):
    """Admin approves or rejects a donation request."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE donation SET request_status = %s WHERE donation_id = %s",
            (status, donation_id)
        )
        conn.commit()
        return True
    finally:
        conn.close()


# ──────────────────────────────────────────
# ADMIN FUNCTIONS
# ──────────────────────────────────────────

def get_pending_foods():
    """Returns all food items pending admin approval."""
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT f.*, fp.business_name
            FROM food f
            JOIN food_provider fp ON f.provider_id = fp.provider_id
            WHERE f.is_approved = FALSE
            ORDER BY f.created_at DESC
        """)
        return cursor.fetchall()
    finally:
        conn.close()


def verify_food(food_id, approve=True):
    """Admin approves or rejects a food listing."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        if approve:
            cursor.execute(
                "UPDATE food SET is_approved = TRUE WHERE food_id = %s", (food_id,))
        else:
            cursor.execute(
                "DELETE FROM food WHERE food_id = %s", (food_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def get_all_users():
    """Returns all users (for admin panel)."""
    conn = get_db_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT user_id, name, email, user_role, user_contact, created_at FROM user ORDER BY created_at DESC")
        return cursor.fetchall()
    finally:
        conn.close()


def delete_user(user_id):
    """Admin deletes a user."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user WHERE user_id = %s", (user_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def get_dashboard_stats():
    """Returns stats for admin dashboard."""
    conn = get_db_connection()
    if not conn:
        return {}
    try:
        cursor = conn.cursor(dictionary=True)
        stats = {}
        cursor.execute("SELECT COUNT(*) AS cnt FROM user")
        stats['total_users'] = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(*) AS cnt FROM food WHERE is_approved = TRUE")
        stats['total_food'] = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(*) AS cnt FROM food WHERE is_approved = FALSE")
        stats['pending_food'] = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(*) AS cnt FROM `order`")
        stats['total_orders'] = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(*) AS cnt FROM donation")
        stats['total_donations'] = cursor.fetchone()['cnt']
        return stats
    finally:
        conn.close()
