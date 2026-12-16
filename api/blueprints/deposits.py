from decimal import Decimal, ROUND_HALF_UP

from flask import Blueprint, g, request

import db
import validators as val
from auth_utils import roles_required
from errors import fail, to_decimal
from validators import json_body

bp = Blueprint('deposits', __name__)

CENT = Decimal('0.01')
NO_EDIT = ('Deposits cannot be changed or deleted so the ledger and balance audit stay correct. '
           'Corrections are made with a new transaction.')


def page_params():
    out = []
    for name, default, low, high in (('page', 1, 1, 1000000), ('limit', 20, 1, 100)):
        raw = request.args.get(name)
        if raw is None or raw == '':
            out.append(default)
            continue
        if not raw.isdigit() or not (low <= int(raw) <= high):
            fail(400, 'BAD_VALUE', f'{name} must be a whole number between {low} and {high}', name)
        out.append(int(raw))
    return out[0], out[1]


def parse_items(raw):
    if not isinstance(raw, list) or not 1 <= len(raw) <= 50:
        fail(400, 'BAD_VALUE', 'items must be a list of 1-50 entries', 'items')
    items, seen = [], set()
    for i, it in enumerate(raw, start=1):
        if not isinstance(it, dict):
            fail(400, 'BAD_TYPE', f'items[{i}] must be an object', 'items')
        val.only_fields(it, {'type_id', 'weight_kg'})
        for f in ('type_id', 'weight_kg'):
            if f not in it:
                fail(400, 'REQUIRED', f'items[{i}].{f} is required', f)
        tid = val.int_id(it['type_id'], 'type_id')
        weight = to_decimal(it['weight_kg'], 'weight_kg', 8, 2)
        if tid in seen:
            fail(400, 'DUPLICATE_ITEM', f'type_id {tid} appears more than once', 'items')
        seen.add(tid)
        items.append((tid, weight))
    return items


def active_prices(items):
    # jenis harus ada dan punya harga aktif, pesannya menyebut type_id
    ids = [tid for tid, _ in items]
    marks = ', '.join(['%s'] * len(ids))
    existing = {r['type_id'] for r in db.query(
        f'SELECT type_id FROM waste_type WHERE type_id IN ({marks})', ids)}
    prices = {r['type_id']: r['price_per_kg'] for r in db.query(
        f'SELECT type_id, price_per_kg FROM price_list '
        f'WHERE valid_to IS NULL AND type_id IN ({marks})', ids)}
    for tid in ids:
        if tid not in existing:
            fail(404, 'NOT_FOUND', f'Waste type {tid} not found', 'items')
        if tid not in prices:
            fail(400, 'NO_ACTIVE_PRICE', f'Waste type {tid} has no active price', 'items')
    return prices


@bp.post('/deposits')
@roles_required('officer')
def create_deposit():
    data = json_body()
    val.only_fields(data, {'customer_id', 'drop_point_id', 'items'})
    for f in ('customer_id', 'drop_point_id', 'items'):
        if f not in data:
            fail(400, 'REQUIRED', f'{f} is required', f)
    cid = val.int_id(data['customer_id'], 'customer_id')
    dpid = val.int_id(data['drop_point_id'], 'drop_point_id')
    items = parse_items(data['items'])

    if db.query('SELECT 1 FROM customer WHERE customer_id = %s', (cid,), one=True) is None:
        fail(404, 'NOT_FOUND', 'Customer not found', 'customer_id')
    if db.query('SELECT 1 FROM drop_point WHERE drop_point_id = %s', (dpid,), one=True) is None:
        fail(404, 'NOT_FOUND', 'Drop point not found', 'drop_point_id')

    conn = db.get_db()
    conn.rollback()   # akhiri transaksi baca dari pre-check, supaya data berikutnya segar
    try:
        # kunci baris customer dulu, operasi lain pada customer ini menunggu
        row = db.query('SELECT balance FROM customer WHERE customer_id = %s FOR UPDATE',
                       (cid,), one=True)
        old_balance = row['balance']
        prices = active_prices(items)

        dep_id, _ = db.execute(
            'INSERT INTO deposit (customer_id, staff_id, drop_point_id) VALUES (%s, %s, %s)',
            (cid, g.user_id, dpid))      # staff_id dari token, bukan dari body

        total = Decimal('0.00')
        for tid, weight in items:
            price = prices[tid]
            subtotal = (weight * price).quantize(CENT, ROUND_HALF_UP)
            db.execute(
                'INSERT INTO deposit_item (deposit_id, type_id, weight_kg, price_applied, subtotal) '
                'VALUES (%s, %s, %s, %s, %s)', (dep_id, tid, weight, price, subtotal))
            total += subtotal
        if total <= 0:
            fail(400, 'RULE_VIOLATED', 'Deposit total must be greater than 0', 'items')

        new_balance = old_balance + total
        db.execute('UPDATE deposit SET total_amount = %s WHERE deposit_id = %s', (total, dep_id))
        db.execute('UPDATE customer SET balance = %s WHERE customer_id = %s', (new_balance, cid))
        db.execute(
            'INSERT INTO balance_ledger (customer_id, entry_type, reference_id, amount, balance_after) '
            "VALUES (%s, 'deposit', %s, %s, %s)", (cid, dep_id, total, new_balance))

        saved = db.query('SELECT COUNT(*) AS n FROM deposit_item WHERE deposit_id = %s',
                         (dep_id,), one=True)['n']
        if saved != len(items):
            raise RuntimeError('Item count mismatch, deposit cancelled')
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {'deposit_id': dep_id, 'total_amount': total, 'new_balance': new_balance}, 201


@bp.get('/deposits')
@roles_required('admin', 'officer')
def list_deposits():
    page, limit = page_params()
    where, params = '', []
    raw = request.args.get('customer_id')
    if raw is not None and raw != '':
        if not raw.isdigit() or int(raw) < 1:
            fail(400, 'BAD_TYPE', 'customer_id must be a positive integer', 'customer_id')
        where, params = 'WHERE customer_id = %s', [int(raw)]
    total = db.query(f'SELECT COUNT(*) AS n FROM deposit {where}', params, one=True)['n']
    items = db.query(
        'SELECT deposit_id, customer_id, staff_id, drop_point_id, deposited_at, total_amount '
        f'FROM deposit {where} ORDER BY deposit_id DESC LIMIT %s OFFSET %s',
        params + [limit, (page - 1) * limit])
    return {'page': page, 'limit': limit, 'total': total, 'items': items}


@bp.get('/deposits/<int:did>')
@roles_required('admin', 'officer')
def get_deposit(did):
    dep = db.query(
        'SELECT deposit_id, customer_id, staff_id, drop_point_id, deposited_at, total_amount '
        'FROM deposit WHERE deposit_id = %s', (did,), one=True)
    if dep is None:
        fail(404, 'NOT_FOUND', 'Deposit not found')
    dep['items'] = db.query(
        'SELECT i.type_id, t.name, i.weight_kg, i.price_applied, i.subtotal '
        'FROM deposit_item i JOIN waste_type t ON t.type_id = i.type_id '
        'WHERE i.deposit_id = %s ORDER BY i.item_id', (did,))
    return dep


@bp.route('/deposits', methods=['PUT', 'DELETE'])
@bp.route('/deposits/<int:did>', methods=['PUT', 'DELETE'])
def not_allowed(did=None):
    fail(405, 'NOT_ALLOWED', NO_EDIT)