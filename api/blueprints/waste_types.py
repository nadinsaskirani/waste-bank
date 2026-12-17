from flask import Blueprint

import db
import validators as val
from auth_utils import login_required, roles_required
from errors import fail
from validators import json_body

bp = Blueprint('waste_types', __name__)

COLS = 'type_id, category_id, name'


def get_type(tid):
    row = db.query(f'SELECT {COLS} FROM waste_type WHERE type_id = %s', (tid,), one=True)
    if row is None:
        fail(404, 'NOT_FOUND', 'Waste type not found')
    return row


def check_category(cid):
    # cek dulu supaya pesan error menyebut field category_id
    if db.query('SELECT 1 FROM waste_category WHERE category_id = %s', (cid,), one=True) is None:
        fail(404, 'NOT_FOUND', 'Category not found', 'category_id')


def check_name_free(name, exclude_id=0):
    if db.query('SELECT 1 FROM waste_type WHERE name = %s AND type_id <> %s',
                (name, exclude_id), one=True):
        fail(409, 'DUPLICATE', f'Waste type name "{name}" is already in use', 'name')


@bp.post('/waste-types')
@roles_required('admin')
def create_type():
    data = json_body()
    val.only_fields(data, {'category_id', 'name'})
    cid = val.int_id(data.get('category_id'), 'category_id')
    name = val.text(data.get('name'), 'name', 80)

    check_category(cid)
    check_name_free(name)

    new_id, _ = db.execute('INSERT INTO waste_type (category_id, name) VALUES (%s, %s)',
                           (cid, name))
    db.commit()
    return get_type(new_id), 201


@bp.get('/waste-types')
@login_required
def list_types():
    items = db.query(f'SELECT {COLS} FROM waste_type ORDER BY type_id')
    return {'total': len(items), 'items': items}


@bp.get('/waste-types/<int:tid>')
@login_required
def get_one(tid):
    return get_type(tid)


@bp.put('/waste-types/<int:tid>')
@roles_required('admin')
def update_type(tid):
    data = json_body()
    val.only_fields(data, {'category_id', 'name'})
    if not data:
        fail(400, 'REQUIRED', 'Send at least one of category_id, name')
    get_type(tid)

    sets, params = [], []
    if 'name' in data:
        name = val.text(data['name'], 'name', 80)
        check_name_free(name, tid)
        sets.append('name = %s')
        params.append(name)
    if 'category_id' in data:
        cid = val.int_id(data['category_id'], 'category_id')
        check_category(cid)
        sets.append('category_id = %s')
        params.append(cid)

    params.append(tid)
    db.execute('UPDATE waste_type SET ' + ', '.join(sets) + ' WHERE type_id = %s', params)
    db.commit()
    return get_type(tid)


@bp.delete('/waste-types/<int:tid>')
@roles_required('admin')
def delete_type(tid):
    get_type(tid)
    c = db.query(
        'SELECT (SELECT COUNT(*) FROM deposit_item WHERE type_id = %s) AS items, '
        '(SELECT COUNT(*) FROM price_list WHERE type_id = %s) AS prices',
        (tid, tid), one=True)
    if c['items'] or c['prices']:
        fail(409, 'IN_USE',
             f"Waste type still has {c['prices']} price records and {c['items']} deposit items, "
             "so it cannot be deleted.")
    db.execute('DELETE FROM waste_type WHERE type_id = %s', (tid,))
    db.commit()
    return {'deleted': tid}