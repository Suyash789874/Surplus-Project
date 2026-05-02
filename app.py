# ============================================
# app.py — MAIN FLASK APPLICATION
# You (Leader) owns this file
# Run: python app.py
# ============================================

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from helpers import (
    authenticate_user, register_user, get_user_by_id,
    get_all_food, get_food_by_id, add_food_item,
    get_provider_id_by_user, get_provider_foods,
    book_food, get_user_orders,
    request_donation, get_donations, get_ngo_donations, update_donation_status,
    get_pending_foods, verify_food, get_all_users, delete_user, get_dashboard_stats
)
from functools import wraps

app = Flask(__name__)
app.secret_key = 'surplus_secret_key_2024'  # Change in production


# ──────────────────────────────────────────
# DECORATORS (role-based access control)
# ──────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                flash('Access denied.', 'danger')
                return redirect(url_for('home'))
            return f(*args, **kwargs)
        return decorated
    return decorator


# ──────────────────────────────────────────
# PUBLIC ROUTES
# ──────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('home'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('home'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        user = authenticate_user(email, password)
        if user:
            session['user_id'] = user['user_id']
            session['user_name'] = user['name']
            session['role'] = user['user_role']
            flash(f"Welcome back, {user['name']}!", 'success')
            # Redirect by role
            role_redirects = {
                'provider': 'provider_dashboard',
                'admin': 'admin_dashboard',
                'ngo': 'ngo_dashboard',
                'customer': 'food_list'
            }
            return redirect(url_for(role_redirects.get(user['user_role'], 'home')))
        else:
            flash('Invalid email or password.', 'danger')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('home'))
    if request.method == 'POST':
        data = {
            'name': request.form.get('name', '').strip(),
            'email': request.form.get('email', '').strip(),
            'password': request.form.get('password', '').strip(),
            'role': request.form.get('role', 'customer'),
            'user_contact': request.form.get('user_contact', ''),
            'address': request.form.get('address', ''),
            'business_name': request.form.get('business_name', ''),
            'location': request.form.get('location', ''),
            'provider_type': request.form.get('provider_type', 'restaurant'),
        }
        if register_user(data):
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Email already exists or registration failed.', 'danger')
    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ──────────────────────────────────────────
# SHARED / HOME
# ──────────────────────────────────────────

@app.route('/home')
@login_required
def home():
    return render_template('home.html')


# ──────────────────────────────────────────
# CUSTOMER ROUTES
# ──────────────────────────────────────────

@app.route('/food/list')
@login_required
def food_list():
    search = request.args.get('search', '')
    category = request.args.get('category', 'all')
    foods = get_all_food(search=search, category=category)
    return render_template('food_list.html', foods=foods, search=search, category=category)


@app.route('/food/<int:food_id>')
@login_required
def food_detail(food_id):
    food = get_food_by_id(food_id)
    if not food:
        flash('Food item not found.', 'danger')
        return redirect(url_for('food_list'))
    return render_template('food_detail.html', food=food)


@app.route('/book', methods=['POST'])
@login_required
@role_required('customer')
def book_food_route():
    food_id = request.form.get('food_id')
    quantity = int(request.form.get('quantity', 1))
    order_id = book_food(session['user_id'], food_id, quantity)
    if order_id:
        flash('Booking confirmed! 🎉', 'success')
        return redirect(url_for('my_orders'))
    else:
        flash('Booking failed. Food may be unavailable.', 'danger')
        return redirect(url_for('food_list'))


@app.route('/my-orders')
@login_required
@role_required('customer')
def my_orders():
    orders = get_user_orders(session['user_id'])
    return render_template('my_orders.html', orders=orders)


# ──────────────────────────────────────────
# PROVIDER ROUTES
# ──────────────────────────────────────────

@app.route('/provider')
@login_required
@role_required('provider')
def provider_dashboard():
    provider_id = get_provider_id_by_user(session['user_id'])
    foods = get_provider_foods(provider_id) if provider_id else []
    return render_template('provider_dashboard.html', foods=foods, provider_id=provider_id)


@app.route('/food/add', methods=['GET', 'POST'])
@login_required
@role_required('provider')
def add_food():
    if request.method == 'POST':
        provider_id = get_provider_id_by_user(session['user_id'])
        if not provider_id:
            flash('Provider profile not found.', 'danger')
            return redirect(url_for('provider_dashboard'))
        data = {
            'food_name': request.form.get('food_name'),
            'food_category': request.form.get('food_category'),
            'quantity': request.form.get('quantity'),
            'food_price': request.form.get('food_price', 0),
            'expiry_time': request.form.get('expiry_time'),
            'img_url': request.form.get('img_url', ''),
        }
        if add_food_item(provider_id, data):
            flash('Food submitted for admin approval!', 'success')
        else:
            flash('Failed to add food.', 'danger')
        return redirect(url_for('provider_dashboard'))
    return render_template('add_food.html')


# ──────────────────────────────────────────
# NGO ROUTES
# ──────────────────────────────────────────

@app.route('/ngo')
@login_required
@role_required('ngo')
def ngo_dashboard():
    foods = get_all_food()
    my_donations = get_ngo_donations(session['user_id'])
    return render_template('ngo_dashboard.html', foods=foods, my_donations=my_donations)


@app.route('/donate', methods=['POST'])
@login_required
@role_required('ngo')
def request_donation_route():
    food_id = request.form.get('food_id') or None
    message = request.form.get('message', '')
    if request_donation(session['user_id'], food_id, message):
        flash('Donation request sent!', 'success')
    else:
        flash('Failed to send donation request.', 'danger')
    return redirect(url_for('ngo_dashboard'))


# ──────────────────────────────────────────
# ADMIN ROUTES
# ──────────────────────────────────────────

@app.route('/admin')
@login_required
@role_required('admin')
def admin_dashboard():
    stats = get_dashboard_stats()
    pending_foods = get_pending_foods()
    donations = get_donations()
    users = get_all_users()
    return render_template('admin_dashboard.html',
                           stats=stats,
                           pending_foods=pending_foods,
                           donations=donations,
                           users=users)


@app.route('/admin/verify', methods=['POST'])
@login_required
@role_required('admin')
def admin_verify():
    food_id = request.form.get('food_id')
    action = request.form.get('action')  # 'approve' or 'reject'
    verify_food(food_id, approve=(action == 'approve'))
    flash(f'Food {action}d successfully.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/donation/update', methods=['POST'])
@login_required
@role_required('admin')
def admin_donation_update():
    donation_id = request.form.get('donation_id')
    status = request.form.get('status')
    update_donation_status(donation_id, status)
    flash('Donation status updated.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/user/delete', methods=['POST'])
@login_required
@role_required('admin')
def admin_delete_user():
    user_id = request.form.get('user_id')
    delete_user(user_id)
    flash('User deleted.', 'success')
    return redirect(url_for('admin_dashboard'))


# ──────────────────────────────────────────
# RUN
# ──────────────────────────────────────────

if __name__ == '__main__':
    import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
