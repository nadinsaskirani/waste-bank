from flask import Blueprint

import db
import validators as val
from auth_utils import login_required, roles_required
from errors import fail
from validators import json_body

bp = Blueprint('waste_categories', __name__)

COLS = 'category_id, name'


def get_category(cid):
    row = db.query(f'SELECT {COLS} FROM waste_category WHERE category_id = %s', (cid,), one=True)
    if row is None:
        fail(404, 'NOT_FOUND', 'Waste category not found')
    return row


def check_name_free(name, exclude_id=None):
    # waste_category.name is UNIQUE, so give a clear message before MySQL does
    if exclude_id is None:
        taken = db.query('SELECT 1 FROM waste_category WHERE name = %s', (name,), one=True)
    else:
        taken = db.query('SELECT 1 FROM waste_category WHERE name = %s AND category_id <> %s',
                         (name, exclude_id), one=True)
    if taken:
        fail(409, 'DUPLICATE', 'Category name is already in use', 'name')


@bp.post('/waste-categories')
@roles_required('admin')
def create_category():
    data = json_body()
    val.only_fields(data, {'name'})
    name = val.text(data.get('name'), 'name', 50)
    check_name_free(name)

    new_id, _ = db.execute('INSERT INTO waste_category (name) VALUES (%s)', (name,))
    db.commit()
    return get_category(new_id), 201


@bp.get('/waste-categories')
@login_required
def list_categories():
    items = db.query(f'SELECT {COLS} FROM waste_category ORDER BY category_id')
    return {'total': len(items), 'items': items}


@bp.get('/waste-categories/<int:cid>')
@login_required
def get_one(cid):
    return get_category(cid)


@bp.put('/waste-categories/<int:cid>')
@roles_required('admin')
def update_category(cid):
    data = json_body()
    val.only_fields(data, {'name'})
    if 'name' not in data:
        fail(400, 'REQUIRED', 'name is required', 'name')
    get_category(cid)

    name = val.text(data['name'], 'name', 50)
    check_name_free(name, exclude_id=cid)
    db.execute('UPDATE waste_category SET name = %s WHERE category_id = %s', (name, cid))
    db.commit()
    return get_category(cid)


@bp.delete('/waste-categories/<int:cid>')
@roles_required('admin')
def delete_category(cid):
    get_category(cid)
    n = db.query('SELECT COUNT(*) AS n FROM waste_type WHERE category_id = %s',
                 (cid,), one=True)['n']
    if n:
        word = 'waste type' if n == 1 else 'waste types'
        fail(409, 'IN_USE',
             f'Category still holds {n} {word}; move or delete them first.')
    # a race between the count and the delete ends in MySQL error 1451,
    # which errors.py translates to 409 IN_USE
    db.execute('DELETE FROM waste_category WHERE category_id = %s', (cid,))
    db.commit()
    return {'deleted': cid}
