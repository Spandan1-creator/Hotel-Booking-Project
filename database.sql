
CREATE DATABASE IF NOT EXISTS world_hotels;

USE world_hotels;


-- 1. USERS TABLE
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('customer', 'admin') DEFAULT 'customer'
);


-- 2. HOTELS TABLE
CREATE TABLE hotels (
    hotel_id INT AUTO_INCREMENT PRIMARY KEY,
    hotel_name VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    address VARCHAR(255),
    description TEXT,
    standard_peak_price DECIMAL(10,2) NOT NULL,
    standard_offpeak_price DECIMAL(10,2) NOT NULL
);


-- 3. ROOMS TABLE
CREATE TABLE rooms (
    room_id INT AUTO_INCREMENT PRIMARY KEY,
    hotel_id INT NOT NULL,
    room_type ENUM('Standard', 'Double', 'Family') NOT NULL,
    total_rooms INT NOT NULL,
    max_guests INT NOT NULL,

    FOREIGN KEY (hotel_id)
    REFERENCES hotels(hotel_id),

    UNIQUE (hotel_id, room_type)
);


-- 4. CURRENCIES TABLE
CREATE TABLE currencies (
    currency_id INT AUTO_INCREMENT PRIMARY KEY,
    currency_code VARCHAR(10) UNIQUE NOT NULL,
    currency_name VARCHAR(50) NOT NULL,
    exchange_rate DECIMAL(12,4) NOT NULL
);


-- 5. BOOKINGS TABLE
CREATE TABLE bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    room_id INT NOT NULL,
    currency_id INT NOT NULL,

    check_in DATE NOT NULL,
    check_out DATE NOT NULL,
    guests INT NOT NULL,
    number_of_rooms INT NOT NULL DEFAULT 1,

    total_price DECIMAL(12,2) NOT NULL,
    discount DECIMAL(12,2) DEFAULT 0,
    cancellation_charge DECIMAL(12,2) DEFAULT 0,

    booking_status ENUM(
        'Confirmed',
        'Cancelled',
        'Completed'
    ) DEFAULT 'Confirmed',

    payment_status ENUM(
        'Pending',
        'Paid',
        'Refunded'
    ) DEFAULT 'Pending',

    FOREIGN KEY (user_id)
    REFERENCES users(user_id),

    FOREIGN KEY (room_id)
    REFERENCES rooms(room_id),

    FOREIGN KEY (currency_id)
    REFERENCES currencies(currency_id)
);


-- ADD SAMPLE HOTELS

INSERT INTO hotels
(hotel_name, city, address, description,
 standard_peak_price, standard_offpeak_price)
VALUES
('World Hotels London', 'London',
 'London, UK', 'A comfortable hotel in London.', 200, 100),

('World Hotels Bristol', 'Bristol',
 'Bristol, UK', 'A comfortable hotel in Bristol.', 140, 70);


-- ADD ROOM TYPES FOR LONDON (160 ROOMS)

INSERT INTO rooms
(hotel_id, room_type, total_rooms, max_guests)
VALUES
(1, 'Standard', 48, 1),
(1, 'Double', 80, 2),
(1, 'Family', 32, 4);


-- ADD ROOM TYPES FOR BRISTOL (100 ROOMS)

INSERT INTO rooms
(hotel_id, room_type, total_rooms, max_guests)
VALUES
(2, 'Standard', 30, 1),
(2, 'Double', 50, 2),
(2, 'Family', 20, 4);


-- ADD DEFAULT CURRENCY

INSERT INTO currencies
(currency_code, currency_name, exchange_rate)
VALUES
('GBP', 'British Pound', 1.0000);
