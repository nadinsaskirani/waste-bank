-- P4: analysis queries. Run on the clean waste_bank database.
USE waste_bank;

-- Query 1: Monthly waste per category
SELECT DATE_FORMAT(d.deposited_at, '%Y-%m') AS month, c.name AS category,
       SUM(i.weight_kg) AS total_kg, SUM(i.subtotal) AS total_value
FROM deposit d
JOIN deposit_item i   ON i.deposit_id = d.deposit_id
JOIN waste_type t     ON t.type_id = i.type_id
JOIN waste_category c ON c.category_id = t.category_id
GROUP BY month, c.category_id, c.name
ORDER BY month, c.name;

-- Query 2: Volume and value per waste type
SELECT t.name AS waste_type, c.name AS category,
       SUM(i.weight_kg) AS total_kg, SUM(i.subtotal) AS total_value
FROM deposit_item i
JOIN waste_type t     ON t.type_id = i.type_id
JOIN waste_category c ON c.category_id = t.category_id
GROUP BY t.type_id, t.name, c.name
ORDER BY total_kg DESC;

-- Query 3: Top 10 customers
SELECT cu.customer_id, cu.full_name, COUNT(*) AS deposits, SUM(d.total_amount) AS total_value
FROM customer cu
JOIN deposit d ON d.customer_id = cu.customer_id
GROUP BY cu.customer_id, cu.full_name
ORDER BY total_value DESC
LIMIT 10;

-- Query 4: Drop point performance
SELECT p.name AS drop_point, COUNT(DISTINCT d.deposit_id) AS deposits,
       SUM(i.weight_kg) AS total_kg, SUM(i.subtotal) AS total_value
FROM drop_point p
JOIN deposit d      ON d.drop_point_id = p.drop_point_id
JOIN deposit_item i ON i.deposit_id = d.deposit_id
GROUP BY p.drop_point_id, p.name
ORDER BY total_kg DESC;

-- Query 5: Price review: volume down more than 30% (last 30 days vs previous 30)
WITH last AS (SELECT MAX(deposited_at) AS as_of FROM deposit),
w AS (
  SELECT i.type_id,
    SUM(CASE WHEN d.deposited_at >  l.as_of - INTERVAL 30 DAY THEN i.weight_kg ELSE 0 END) AS kg_last_30,
    SUM(CASE WHEN d.deposited_at <= l.as_of - INTERVAL 30 DAY THEN i.weight_kg ELSE 0 END) AS kg_prev_30
  FROM deposit d
  JOIN deposit_item i ON i.deposit_id = d.deposit_id
  CROSS JOIN last l
  WHERE d.deposited_at > l.as_of - INTERVAL 60 DAY AND d.deposited_at <= l.as_of
  GROUP BY i.type_id
)
SELECT t.type_id, t.name AS waste_type, pr.price_per_kg, w.kg_prev_30, w.kg_last_30,
       ROUND((w.kg_last_30 - w.kg_prev_30) / w.kg_prev_30 * 100, 1) AS change_pct
FROM w
JOIN waste_type t ON t.type_id = w.type_id
LEFT JOIN price_list pr ON pr.type_id = t.type_id AND pr.valid_to IS NULL
WHERE w.kg_prev_30 > 0 AND w.kg_last_30 < w.kg_prev_30 * 0.7
ORDER BY change_pct;

-- Query 6: Balance mismatch audit (must be empty)
SELECT cu.customer_id, cu.full_name, cu.balance,
       COALESCE(SUM(b.amount), 0) AS ledger_total
FROM customer cu
LEFT JOIN balance_ledger b ON b.customer_id = cu.customer_id
GROUP BY cu.customer_id, cu.full_name, cu.balance
HAVING cu.balance <> ledger_total;
