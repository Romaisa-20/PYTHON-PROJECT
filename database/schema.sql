-- database schema


CREATE DATABASE IF NOT EXISTS hotel_booking_db;
USE hotel_booking_db;

CREATE TABLE IF NOT EXISTS users (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(100) NOT NULL,
 email VARCHAR(120) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 role ENUM('customer','admin') NOT NULL DEFAULT 'customer'
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS hotels (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(120) NOT NULL,
 city VARCHAR(80) NOT NULL,
 description TEXT,
 image_url VARCHAR(500)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS room_types (
 id INT AUTO_INCREMENT PRIMARY KEY,
 hotel_id INT NOT NULL,
 name VARCHAR(80) NOT NULL,
 description TEXT,
 base_price DECIMAL(10,2) NOT NULL,
 max_guests INT NOT NULL,
 FOREIGN KEY (hotel_id) REFERENCES hotels(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS rooms (
 id INT AUTO_INCREMENT PRIMARY KEY,
 room_type_id INT NOT NULL,
 room_number VARCHAR(20) NOT NULL,
 status ENUM('active','maintenance') NOT NULL DEFAULT 'active',
 UNIQUE(room_type_id,room_number),
 FOREIGN KEY (room_type_id) REFERENCES room_types(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS amenities (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(80) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS room_amenities (
 room_type_id INT NOT NULL,
 amenity_id INT NOT NULL,
 PRIMARY KEY(room_type_id,amenity_id),
 FOREIGN KEY (room_type_id) REFERENCES room_types(id),
 FOREIGN KEY (amenity_id) REFERENCES amenities(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pricing_rules (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(100) NOT NULL,
 rule_type ENUM('season','occupancy','lead_time') NOT NULL,
 start_date DATE NULL,
 end_date DATE NULL,
 min_occupancy DECIMAL(5,2) NULL,
 max_lead_days INT NULL,
 percent_change DECIMAL(6,2) NOT NULL,
 active TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS bookings (
 id INT AUTO_INCREMENT PRIMARY KEY,
 user_id INT NOT NULL,
 room_id INT NOT NULL,
 check_in DATE NOT NULL,
 check_out DATE NOT NULL,
 guests INT NOT NULL,
 total_price DECIMAL(10,2) NOT NULL,
 status ENUM('confirmed','cancelled','checked_out') NOT NULL DEFAULT 'confirmed',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (user_id) REFERENCES users(id),
 FOREIGN KEY (room_id) REFERENCES rooms(id),
 CHECK(check_out > check_in),
 CHECK(guests > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
 id INT AUTO_INCREMENT PRIMARY KEY,
 booking_id INT NOT NULL,
 amount DECIMAL(10,2) NOT NULL,
 payment_status ENUM('paid','refunded','pending') NOT NULL DEFAULT 'paid',
 FOREIGN KEY (booking_id) REFERENCES bookings(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reviews (
 id INT AUTO_INCREMENT PRIMARY KEY,
 booking_id INT NOT NULL UNIQUE,
 user_id INT NOT NULL,
 rating INT NOT NULL,
 comment TEXT,
 FOREIGN KEY (booking_id) REFERENCES bookings(id),
 FOREIGN KEY (user_id) REFERENCES users(id),
 CHECK(rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;
