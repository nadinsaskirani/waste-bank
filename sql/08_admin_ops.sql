-- 08_admin_ops.sql: operations run as the admin account (admin_user, role admin_role)
-- Prerequisite: sql\07_dcl.sql was run once as root.
-- Run as admin_user, NOT as root (the password is typed at the prompt):
--   mysql -u admin_user -p --force -t waste_bank_demo < sql\08_admin_ops.sql
-- --force keeps going after an error, so the three refused statements in part 4
-- print their error and the script continues. -t prints results as tables.

-- 0. Who am I and what may I do ------------------------------------------------
SELECT CURRENT_USER() AS logged_in_as, CURRENT_ROLE() AS active_role;
SHOW GRANTS FOR CURRENT_USER() USING 'admin_role';

-- 0b. Clean up leftovers from an earlier run of this script (safe to repeat) ----
DELETE FROM waste_type     WHERE name = 'Admin Demo Type';
DELETE FROM waste_category WHERE name = 'Admin Demo Category';
DELETE FROM drop_point     WHERE name LIKE 'Admin Demo Drop Point%';

-- 1. Master data management: create, read, update, delete (allowed) ------------
INSERT INTO waste_category (name) VALUES ('Admin Demo Category');
SET @cat := LAST_INSERT_ID();

INSERT INTO waste_type (category_id, name) VALUES (@cat, 'Admin Demo Type');

INSERT INTO drop_point (name, address)
VALUES ('Admin Demo Drop Point', 'Jl. Demo Admin No. 1, Singaraja');
SET @dp := LAST_INSERT_ID();

SELECT * FROM drop_point WHERE drop_point_id = @dp;

UPDATE drop_point
   SET name = 'Admin Demo Drop Point 2', address = 'Jl. Demo Admin No. 2, Singaraja'
 WHERE drop_point_id = @dp;

SELECT * FROM drop_point WHERE drop_point_id = @dp;

-- Remove the demo rows again. They have no history, so DELETE is allowed.
DELETE FROM drop_point     WHERE drop_point_id = @dp;
DELETE FROM waste_type     WHERE name = 'Admin Demo Type';
DELETE FROM waste_category WHERE category_id = @cat;

-- 2. Reading reports and using the stored objects (SELECT and EXECUTE) ---------
SELECT * FROM v_current_price;
SELECT * FROM v_monthly_volume ORDER BY `month` DESC LIMIT 5;

-- balance column versus the balance rebuilt from the ledger (they must match)
SELECT customer_id,
       balance,
       fn_balance_from_ledger(customer_id) AS balance_from_ledger
  FROM customer
 WHERE customer_id IN (1, 2, 3);

-- Changing a price goes through the procedure (this changes prices for real,
-- so it is commented out; remove the two dashes only when it is really needed):
-- CALL sp_set_price(1, 1, 5000.00);

-- 3. Check that the demo rows are gone (expected: 0, 0, 0) ---------------------
SELECT (SELECT COUNT(*) FROM drop_point     WHERE name LIKE 'Admin Demo Drop Point%') AS demo_drop_points,
       (SELECT COUNT(*) FROM waste_type     WHERE name = 'Admin Demo Type')            AS demo_types,
       (SELECT COUNT(*) FROM waste_category WHERE name = 'Admin Demo Category')        AS demo_categories;

-- 4. Operations the admin account must NOT be able to do -----------------------
-- Transaction tables are append-only: admin_role has no DELETE on them.
-- MySQL checks the privilege before it looks at the WHERE clause, so id -1 is
-- harmless even if this file is run by mistake with a stronger account.
-- Expected: ERROR 1142 (42000): DELETE command denied to user 'admin_user'@'localhost'
DELETE FROM deposit        WHERE deposit_id = -1;
DELETE FROM balance_ledger WHERE ledger_id  = -1;

-- Managing accounts and privileges belongs to root only.
-- Expected: ERROR 1044 (42000): Access denied for user 'admin_user'@'localhost'
GRANT SELECT ON waste_bank_demo.* TO 'report_user'@'localhost';
