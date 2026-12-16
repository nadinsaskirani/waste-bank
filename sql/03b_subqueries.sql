-- P4: three subqueries and one EXPLAIN
USE waste_bank;

-- S1: customers whose total deposits are above the average customer
SELECT cu.full_name, s.total_value
FROM (SELECT customer_id, SUM(total_amount) AS total_value FROM deposit GROUP BY customer_id) s
JOIN customer cu ON cu.customer_id = s.customer_id
WHERE s.total_value > (SELECT AVG(x.t) FROM
      (SELECT SUM(total_amount) AS t FROM deposit GROUP BY customer_id) x)
ORDER BY s.total_value DESC
LIMIT 10;

-- S2: waste types priced above the average active price
SELECT t.name, p.price_per_kg
FROM waste_type t
JOIN price_list p ON p.type_id = t.type_id AND p.valid_to IS NULL
WHERE p.price_per_kg > (SELECT AVG(price_per_kg) FROM price_list WHERE valid_to IS NULL)
ORDER BY p.price_per_kg DESC;

-- S3: customers with no deposit in the last 30 days of data (correlated subquery)
SELECT cu.customer_id, cu.full_name
FROM customer cu
WHERE NOT EXISTS (
  SELECT 1 FROM deposit d
  WHERE d.customer_id = cu.customer_id
    AND d.deposited_at > (SELECT MAX(deposited_at) FROM deposit) - INTERVAL 30 DAY
);

EXPLAIN ANALYZE
SELECT cu.full_name FROM customer cu
WHERE NOT EXISTS (
  SELECT 1 FROM deposit d
  WHERE d.customer_id = cu.customer_id AND d.deposited_at >= '2026-09-01'
);
