-- 07_dcl.sql: roles, users and privileges for waste_bank_demo
-- Run as root from the repo folder:  mysql -u root < sql\07_dcl.sql
-- These are throwaway LOCAL demo passwords, never reuse a real password here.

DROP USER IF EXISTS 'admin_user'@'localhost';
DROP USER IF EXISTS 'officer_user'@'localhost';
DROP USER IF EXISTS 'report_user'@'localhost';
DROP USER IF EXISTS 'api_user'@'localhost';
DROP ROLE IF EXISTS 'admin_role', 'officer_role', 'report_role';

CREATE ROLE 'admin_role', 'officer_role', 'report_role';

-- admin: manages master data, no DELETE on transaction tables (they are append-only)
GRANT SELECT, INSERT, UPDATE, EXECUTE ON waste_bank_demo.* TO 'admin_role';
GRANT DELETE ON waste_bank_demo.customer TO 'admin_role';
GRANT DELETE ON waste_bank_demo.staff TO 'admin_role';
GRANT DELETE ON waste_bank_demo.drop_point TO 'admin_role';
GRANT DELETE ON waste_bank_demo.waste_category TO 'admin_role';
GRANT DELETE ON waste_bank_demo.waste_type TO 'admin_role';

-- officer: withdraw through the procedure, deposit through Transaction 1, never DELETE
GRANT EXECUTE ON PROCEDURE waste_bank_demo.sp_withdraw TO 'officer_role';
GRANT SELECT, INSERT, UPDATE ON waste_bank_demo.customer TO 'officer_role';
GRANT SELECT, INSERT, UPDATE ON waste_bank_demo.deposit TO 'officer_role';
GRANT SELECT, INSERT, UPDATE ON waste_bank_demo.deposit_item TO 'officer_role';
GRANT SELECT, INSERT, UPDATE ON waste_bank_demo.balance_ledger TO 'officer_role';
GRANT SELECT ON waste_bank_demo.price_list TO 'officer_role';
GRANT SELECT ON waste_bank_demo.waste_type TO 'officer_role';
GRANT SELECT ON waste_bank_demo.drop_point TO 'officer_role';
GRANT SELECT ON waste_bank_demo.withdrawal TO 'officer_role';

-- report: read only
GRANT SELECT ON waste_bank_demo.* TO 'report_role';

CREATE USER 'admin_user'@'localhost' IDENTIFIED BY 'Admin_Demo1';
CREATE USER 'officer_user'@'localhost' IDENTIFIED BY 'Officer_Demo1';
CREATE USER 'report_user'@'localhost' IDENTIFIED BY 'Report_Demo1';
GRANT 'admin_role' TO 'admin_user'@'localhost';
GRANT 'officer_role' TO 'officer_user'@'localhost';
GRANT 'report_role' TO 'report_user'@'localhost';
-- without this the roles are not active when the user logs in
SET DEFAULT ROLE 'admin_role' TO 'admin_user'@'localhost';
SET DEFAULT ROLE 'officer_role' TO 'officer_user'@'localhost';
SET DEFAULT ROLE 'report_role' TO 'report_user'@'localhost';

-- the API connects as api_user (DELETE only on master tables)
CREATE USER 'api_user'@'localhost' IDENTIFIED BY 'Api_Demo1';
GRANT SELECT, INSERT, UPDATE, EXECUTE ON waste_bank_demo.* TO 'api_user'@'localhost';
GRANT DELETE ON waste_bank_demo.customer TO 'api_user'@'localhost';
GRANT DELETE ON waste_bank_demo.staff TO 'api_user'@'localhost';
GRANT DELETE ON waste_bank_demo.drop_point TO 'api_user'@'localhost';
GRANT DELETE ON waste_bank_demo.waste_category TO 'api_user'@'localhost';
GRANT DELETE ON waste_bank_demo.waste_type TO 'api_user'@'localhost';

FLUSH PRIVILEGES;