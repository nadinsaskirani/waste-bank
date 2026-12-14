DELIMITER //

CREATE PROCEDURE sp_withdraw(
  IN p_customer_id INT, IN p_staff_id INT, IN p_amount DECIMAL(12,2))
BEGIN
  DECLARE v_balance DECIMAL(12,2);
  DECLARE v_wd INT;

  # kalau ada error, batalkan semua lalu teruskan error-nya
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    RESIGNAL;
  END;

  START TRANSACTION;

  SELECT balance INTO v_balance FROM customer
  WHERE customer_id = p_customer_id FOR UPDATE;

  IF v_balance IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Customer not found';
  END IF;
  IF p_amount <= 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Invalid amount';
  END IF;
  IF v_balance < p_amount THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient balance';
  END IF;

  INSERT INTO withdrawal (customer_id, staff_id, amount)
  VALUES (p_customer_id, p_staff_id, p_amount);
  SET v_wd = LAST_INSERT_ID();

  UPDATE customer SET balance = balance - p_amount
  WHERE customer_id = p_customer_id;

  INSERT INTO balance_ledger (customer_id, entry_type, reference_id, amount, balance_after)
  VALUES (p_customer_id, 'withdrawal', v_wd, -p_amount, v_balance - p_amount);

  COMMIT;
END //

DELIMITER ;