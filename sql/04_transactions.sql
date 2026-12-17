USE waste_bank_demo;
START TRANSACTION;

# kunci baris customer dulu supaya proses lain menunggu
SELECT balance INTO @old_balance FROM customer WHERE customer_id = 5 FOR UPDATE;

INSERT INTO deposit (customer_id, staff_id, drop_point_id) VALUES (5, 2, 1);
SET @dep = LAST_INSERT_ID();

# PET bottle 4.5 kg dan cardboard 3.0 kg pada harga aktif
INSERT INTO deposit_item (deposit_id, type_id, weight_kg, price_applied, subtotal)
SELECT @dep, 1, 4.50, price_per_kg, ROUND(4.50 * price_per_kg, 2)
FROM price_list WHERE type_id = 1 AND valid_to IS NULL;

INSERT INTO deposit_item (deposit_id, type_id, weight_kg, price_applied, subtotal)
SELECT @dep, 4, 3.00, price_per_kg, ROUND(3.00 * price_per_kg, 2)
FROM price_list WHERE type_id = 4 AND valid_to IS NULL;

SELECT SUM(subtotal) INTO @total FROM deposit_item WHERE deposit_id = @dep;
UPDATE deposit SET total_amount = @total WHERE deposit_id = @dep;

UPDATE customer SET balance = @old_balance + @total WHERE customer_id = 5;

INSERT INTO balance_ledger (customer_id, entry_type, reference_id, amount, balance_after)
VALUES (5, 'deposit', @dep, @total, @old_balance + @total);

COMMIT;