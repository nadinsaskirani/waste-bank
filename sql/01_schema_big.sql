DROP DATABASE IF EXISTS waste_bank_big;
CREATE DATABASE waste_bank_big CHARACTER SET utf8mb4;
USE waste_bank_big;

CREATE TABLE drop_point (
  drop_point_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(80) NOT NULL,
  address VARCHAR(200) NOT NULL
);

CREATE TABLE staff (
  staff_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  username VARCHAR(40) NOT NULL UNIQUE,
  password_hash CHAR(60) NOT NULL,
  role ENUM('admin','officer') NOT NULL
);

CREATE TABLE customer (
  customer_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  phone VARCHAR(20) NOT NULL UNIQUE,
  address VARCHAR(200),
  username VARCHAR(40) NOT NULL UNIQUE,
  password_hash CHAR(60) NOT NULL,
  balance DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (balance >= 0),
  joined_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE waste_category (
  category_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE waste_type (
  type_id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  name VARCHAR(80) NOT NULL UNIQUE,
  FOREIGN KEY (category_id) REFERENCES waste_category(category_id)
);

CREATE TABLE price_list (
  price_id INT AUTO_INCREMENT PRIMARY KEY,
  type_id INT NOT NULL,
  set_by INT NOT NULL,
  price_per_kg DECIMAL(10,2) NOT NULL CHECK (price_per_kg > 0),
  valid_from DATE NOT NULL,
  valid_to DATE NULL,
  -- equals type_id while the price is active, NULL otherwise
  active_type_id INT GENERATED ALWAYS AS (CASE WHEN valid_to IS NULL THEN type_id END) STORED,
  CONSTRAINT chk_price_dates CHECK (valid_to IS NULL OR valid_to >= valid_from),
  -- NULLs are allowed many times, so this allows only one active price per type
  CONSTRAINT uq_one_active_price UNIQUE (active_type_id),
  FOREIGN KEY (type_id) REFERENCES waste_type(type_id),
  FOREIGN KEY (set_by) REFERENCES staff(staff_id)
);

CREATE TABLE deposit (
  deposit_id INT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT NOT NULL,
  staff_id INT NOT NULL,
  drop_point_id INT NOT NULL,
  deposited_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  total_amount DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
  FOREIGN KEY (customer_id) REFERENCES customer(customer_id),
  FOREIGN KEY (staff_id) REFERENCES staff(staff_id),
  FOREIGN KEY (drop_point_id) REFERENCES drop_point(drop_point_id)
);

CREATE TABLE deposit_item (
  item_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  deposit_id INT NOT NULL,
  type_id INT NOT NULL,
  weight_kg DECIMAL(8,2) NOT NULL CHECK (weight_kg > 0),
  price_applied DECIMAL(10,2) NOT NULL CHECK (price_applied > 0),
  subtotal DECIMAL(12,2) NOT NULL CHECK (subtotal >= 0),
  FOREIGN KEY (deposit_id) REFERENCES deposit(deposit_id),
  FOREIGN KEY (type_id) REFERENCES waste_type(type_id)
);

CREATE TABLE withdrawal (
  withdrawal_id INT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT NOT NULL,
  staff_id INT NOT NULL,
  amount DECIMAL(12,2) NOT NULL CHECK (amount > 0),
  withdrawn_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (customer_id) REFERENCES customer(customer_id),
  FOREIGN KEY (staff_id) REFERENCES staff(staff_id)
);

CREATE TABLE balance_ledger (
  ledger_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT NOT NULL,
  entry_type ENUM('deposit','withdrawal') NOT NULL,
  reference_id INT NOT NULL,
  amount DECIMAL(12,2) NOT NULL CHECK (amount <> 0),
  balance_after DECIMAL(12,2) NOT NULL CHECK (balance_after >= 0),
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  -- one ledger row per deposit or withdrawal
  CONSTRAINT uq_ledger_ref UNIQUE (entry_type, reference_id),
  FOREIGN KEY (customer_id) REFERENCES customer(customer_id)
);
