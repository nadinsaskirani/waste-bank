"""Read-only insight endpoints (P4). Same SQL as sql/03_analysis_queries.sql."""
from flask import Blueprint, request

import db
from auth_utils import roles_required
from errors import fail
from validators import date_str

bp = Blueprint('reports', __name__)

MONTHLY = """
SELECT DATE_FORMAT(d.deposited_at, '%Y-%m') AS month, c.name AS category,
       SUM(i.weight_kg) AS total_kg, SUM(i.subtotal) AS total_value
FROM deposit d
JOIN deposit_item i   ON i.deposit_id = d.deposit_id
JOIN waste_type t     ON t.type_id = i.type_id
JOIN waste_category c ON c.category_id = t.category_id
WHERE d.deposited_at >= %s AND d.deposited_at < %s + INTERVAL 1 DAY
GROUP BY month, c.category_id, c.name
ORDER BY month, c.name"""

PRICE_REVIEW = """
WITH last AS (SELECT COALESCE(%s + INTERVAL 1 DAY - INTERVAL 1 SECOND, MAX(deposited_at)) AS as_of FROM deposit),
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
ORDER BY change_pct"""

TOP_CUSTOMERS = """
SELECT cu.customer_id, cu.full_name, COUNT(*) AS deposits, SUM(d.total_amount) AS total_value
FROM customer cu
JOIN deposit d ON d.customer_id = cu.customer_id
GROUP BY cu.customer_id, cu.full_name
ORDER BY total_value DESC
LIMIT 10"""

DROP_POINTS = """
SELECT p.name AS drop_point, COUNT(DISTINCT d.deposit_id) AS deposits,
       SUM(i.weight_kg) AS total_kg, SUM(i.subtotal) AS total_value
FROM drop_point p
JOIN deposit d      ON d.drop_point_id = p.drop_point_id
JOIN deposit_item i ON i.deposit_id = d.deposit_id
GROUP BY p.drop_point_id, p.name
ORDER BY total_kg DESC"""


def date_arg(name, default=None):
    v = request.args.get(name)
    return default if v is None else date_str(v, name)


@bp.get('/reports/monthly-waste')
@roles_required('admin')
def monthly_waste():
    start = date_arg('from', '2000-01-01')
    end = date_arg('to', '2999-12-31')
    if str(start) > str(end):
        fail(400, 'BAD_DATE', 'from must not be after to', 'from')
    return db.query(MONTHLY, (start, end))


@bp.get('/reports/price-review')
@roles_required('admin')
def price_review():
    return db.query(PRICE_REVIEW, (date_arg('as_of'),))


@bp.get('/reports/top-customers')
@roles_required('admin')
def top_customers():
    return db.query(TOP_CUSTOMERS)


@bp.get('/reports/drop-points')
@roles_required('admin')
def drop_points():
    return db.query(DROP_POINTS)
