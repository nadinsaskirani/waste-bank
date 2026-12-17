USE waste_bank_big;

-- Three drop points in Singaraja. Keep exactly 3: the deposit generator uses ids 1 to 3.
INSERT INTO drop_point (name, address) VALUES
('Drop Point Banyuasri', 'Jl. Ahmad Yani, Kelurahan Banyuasri, Singaraja, Buleleng'),
('Drop Point Pasar Anyar', 'Kawasan Pasar Anyar, Kelurahan Kampung Anyar, Singaraja, Buleleng'),
('Drop Point Kampus Undiksha', 'Jl. Udayana, Banjar Tegal, Singaraja, Buleleng');

-- placeholder hashes, the API script replaces them with real bcrypt hashes later
INSERT INTO staff (full_name, username, password_hash, role) VALUES
('Admin One', 'admin1', REPEAT('x',60), 'admin'),
('Officer One', 'officer1', REPEAT('x',60), 'officer'),
('Officer Two', 'officer2', REPEAT('x',60), 'officer');

INSERT INTO waste_category (name) VALUES
('Plastic'), ('Paper'), ('Metal'), ('Glass'), ('Electronic');

INSERT INTO waste_type (category_id, name) VALUES
(1,'PET bottle'), (1,'HDPE plastic'), (1,'Plastic cup'),
(2,'Cardboard'), (2,'Newspaper'), (2,'Office paper'),
(3,'Aluminum can'), (3,'Iron scrap'), (3,'Copper wire'),
(4,'Clear glass'), (4,'Colored glass'),
(5,'Old phone'), (5,'Small electronics');

INSERT INTO price_list (type_id, set_by, price_per_kg, valid_from) VALUES
(1,1,3500,'2026-01-01'), (2,1,2500,'2026-01-01'), (3,1,1500,'2026-01-01'),
(4,1,2000,'2026-01-01'), (5,1,1800,'2026-01-01'), (6,1,2200,'2026-01-01'),
(7,1,12000,'2026-01-01'), (8,1,3000,'2026-01-01'), (9,1,70000,'2026-01-01'),
(10,1,500,'2026-01-01'), (11,1,300,'2026-01-01'),
(12,1,15000,'2026-01-01'), (13,1,8000,'2026-01-01');

-- 100 customers with Balinese names and Singaraja addresses (usernames user1..user100)
SET SESSION cte_max_recursion_depth = 30000;
INSERT INTO customer (full_name, phone, address, username, password_hash)
WITH RECURSIVE n AS (SELECT 1 AS i UNION ALL SELECT i+1 FROM n WHERE i < 100)
SELECT
  CONCAT(
    ELT(1+MOD(i,8),'Wayan','Made','Nyoman','Ketut','Putu','Kadek','Komang','Gede'), ' ',
    ELT(1+MOD(i*5,12),'Sudiarta','Arimbawa','Wirawan','Sukerta','Darmawan','Pradnyana',
                      'Suartika','Mahendra','Astawa','Sudarsana','Wiratama','Sanjaya')),
  CONCAT('0812000', LPAD(i,4,'0')),
  CONCAT('Jl. ',
    ELT(1+MOD(i*3,8),'Ahmad Yani','Veteran','Gajah Mada','Diponegoro',
                     'Udayana','Pramuka','Surapati','Imam Bonjol'),
    ' No. ', 1+MOD(i*7,60), ', ',
    ELT(1+MOD(i*11,12),'Banyuasri','Kampung Baru','Kampung Anyar','Kaliuntu','Liligundi',
                      'Paket Agung','Kendran','Banjar Jawa','Kampung Bugis','Banjar Tegal',
                      'Banjar Bali','Beratan'),
    ', Singaraja, Buleleng'),
  CONCAT('user', i),
  REPEAT('x',60)
FROM n;

-- 3000 deposits spread over about 9 months
INSERT INTO deposit (customer_id, staff_id, drop_point_id, deposited_at)
WITH RECURSIVE n AS (SELECT 1 AS i UNION ALL SELECT i+1 FROM n WHERE i < 25000)
SELECT 1 + FLOOR(RAND()*100), 2 + FLOOR(RAND()*2), 1 + FLOOR(RAND()*3),
       TIMESTAMP(DATE_ADD('2026-01-01', INTERVAL FLOOR(RAND()*270) DAY),
                 SEC_TO_TIME(28800 + FLOOR(RAND()*32400)))
FROM n;

-- about 4 items per deposit (each type is picked with 30% chance) using the active price
INSERT INTO deposit_item (deposit_id, type_id, weight_kg, price_applied, subtotal)
SELECT d.deposit_id, t.type_id, ROUND(1 + RAND()*9, 2), p.price_per_kg, 0
FROM deposit d
CROSS JOIN waste_type t
JOIN price_list p ON p.type_id = t.type_id AND p.valid_to IS NULL
WHERE RAND() < 0.3;

-- demo pattern: colored glass (type 11) drops sharply in the last weeks
DELETE i FROM deposit_item i
JOIN deposit d ON d.deposit_id = i.deposit_id
WHERE i.type_id = 11 AND d.deposited_at >= '2026-08-25' AND RAND() < 0.85;

UPDATE deposit_item SET subtotal = ROUND(weight_kg * price_applied, 2);
UPDATE deposit d SET total_amount = COALESCE(
  (SELECT SUM(subtotal) FROM deposit_item i WHERE i.deposit_id = d.deposit_id), 0);

-- ledger: one row per deposit, with a running balance per customer
INSERT INTO balance_ledger (customer_id, entry_type, reference_id, amount, balance_after, created_at)
SELECT customer_id, 'deposit', deposit_id, total_amount,
       SUM(total_amount) OVER (PARTITION BY customer_id ORDER BY deposited_at, deposit_id),
       deposited_at
FROM deposit WHERE total_amount > 0
ORDER BY deposited_at, deposit_id;

UPDATE customer c SET balance = COALESCE(
  (SELECT SUM(amount) FROM balance_ledger l WHERE l.customer_id = c.customer_id), 0);
