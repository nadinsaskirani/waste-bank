DELIMITER //

CREATE PROCEDURE sp_set_price(
  IN p_type_id INT, IN p_staff_id INT, IN p_price DECIMAL(10,2))
BEGIN
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    RESIGNAL;
  END;

  IF p_price <= 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Invalid price';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM waste_type WHERE type_id = p_type_id) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Waste type not found';
  END IF;

  START TRANSACTION;

  # tutup harga lama, GREATEST mencegah error kalau harga diubah dua kali sehari
  UPDATE price_list
     SET valid_to = GREATEST(valid_from, DATE_SUB(CURDATE(), INTERVAL 1 DAY))
   WHERE type_id = p_type_id AND valid_to IS NULL;

  INSERT INTO price_list (type_id, set_by, price_per_kg, valid_from)
  VALUES (p_type_id, p_staff_id, p_price, CURDATE());

  COMMIT;
END //

CREATE FUNCTION fn_balance_from_ledger(p_customer_id INT)
RETURNS DECIMAL(12,2) READS SQL DATA
BEGIN
  RETURN (SELECT COALESCE(SUM(amount), 0)
          FROM balance_ledger WHERE customer_id = p_customer_id);
END //

DELIMITER ;

CREATE VIEW v_current_price AS
SELECT t.type_id, t.name, p.price_per_kg, p.valid_from
FROM waste_type t
JOIN price_list p ON p.type_id = t.type_id AND p.valid_to IS NULL;

CREATE VIEW v_monthly_volume AS
SELECT DATE_FORMAT(d.deposited_at, '%Y-%m') AS month,
       c.name AS category, SUM(i.weight_kg) AS total_kg
FROM deposit d
JOIN deposit_item i ON i.deposit_id = d.deposit_id
JOIN waste_type t ON t.type_id = i.type_id
JOIN waste_category c ON c.category_id = t.category_id
GROUP BY month, c.name;