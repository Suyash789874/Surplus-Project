-- ============================================
-- SURPLUS: The Hyperlocal Food Rescue Bridge
-- DATABASE SCHEMA
-- Run this file once to set up the database
-- Command: mysql -u root -pSuyashAdmin < schema.sql
-- ============================================

CREATE DATABASE IF NOT EXISTS surplus_db;
USE surplus_db;

-- USER TABLE
CREATE TABLE IF NOT EXISTS user (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    user_role ENUM('customer', 'provider', 'ngo', 'admin') NOT NULL DEFAULT 'customer',
    user_contact VARCHAR(15),
    address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- FOOD PROVIDER TABLE
CREATE TABLE IF NOT EXISTS food_provider (
    provider_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    business_name VARCHAR(150) NOT NULL,
    location VARCHAR(255),
    type ENUM('restaurant', 'hotel', 'hostel', 'event', 'household', 'other') DEFAULT 'restaurant',
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE
);

-- FOOD TABLE
CREATE TABLE IF NOT EXISTS food (
    food_id INT AUTO_INCREMENT PRIMARY KEY,
    provider_id INT NOT NULL,
    food_name VARCHAR(150) NOT NULL,
    food_category ENUM('veg', 'non-veg', 'vegan') DEFAULT 'veg',
    quantity INT NOT NULL DEFAULT 1,
    food_price DECIMAL(10,2) DEFAULT 0.00,
    expiry_time DATETIME,
    img_url VARCHAR(500),
    is_available BOOLEAN DEFAULT TRUE,
    is_approved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (provider_id) REFERENCES food_provider(provider_id) ON DELETE CASCADE
);

-- ORDER TABLE
CREATE TABLE IF NOT EXISTS `order` (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    food_id INT NOT NULL,
    o_quantity INT NOT NULL DEFAULT 1,
    total_price DECIMAL(10,2),
    order_type ENUM('buy', 'free') DEFAULT 'buy',
    order_status ENUM('pending', 'confirmed', 'cancelled', 'delivered') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(user_id),
    FOREIGN KEY (food_id) REFERENCES food(food_id)
);

-- PAYMENT TABLE
CREATE TABLE IF NOT EXISTS payment (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    payment_method ENUM('cash', 'upi', 'card', 'online') DEFAULT 'cash',
    payment_status ENUM('pending', 'completed', 'failed') DEFAULT 'pending',
    payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES `order`(order_id)
);

-- DONATION TABLE
CREATE TABLE IF NOT EXISTS donation (
    donation_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    food_id INT,
    request_status ENUM('pending', 'approved', 'rejected', 'fulfilled') DEFAULT 'pending',
    message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(user_id),
    FOREIGN KEY (food_id) REFERENCES food(food_id)
);

-- ============================================
-- DEFAULT ADMIN USER
-- Email: admin@surplus.com | Password: admin123
-- ============================================
INSERT IGNORE INTO user (name, email, password, user_role, user_contact)
VALUES ('Admin', 'admin@surplus.com', 'pbkdf2:sha256:260000$admin_hash_placeholder', 'admin', '0000000000');

-- NOTE: After running schema, run this Python snippet to create proper admin:
-- from werkzeug.security import generate_password_hash
-- hash = generate_password_hash('admin123')
-- UPDATE user SET password = '<hash>' WHERE email = 'admin@surplus.com';
