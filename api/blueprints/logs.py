"""MongoDB deposit logs (P4): one log per deposit."""
import os
from datetime import datetime

from flask import Blueprint
from pymongo import MongoClient

import db
from auth_utils import roles_required
from errors import fail
from validators import json_body, only_fields, one_of, text

bp = Blueprint('logs', __name__)

FIELDS = ('contamination_level', 'officer_notes', 'photos')
LEVELS = ('low', 'medium', 'high')
_client = None


def logs():
    global _client
    if _client is None:
        _client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017'),
                              serverSelectionTimeoutMS=3000)
    return _client['waste_bank']['deposit_logs']


def check_deposit(deposit_id):
    if not db.query('SELECT 1 FROM deposit WHERE deposit_id = %s', (deposit_id,), one=True):
        fail(404, 'NOT_FOUND', 'Deposit not found in MySQL')


def clean(data):
    """Validate only the fields that were sent."""
    only_fields(data, FIELDS)
    out = {}
    if 'contamination_level' in data:
        out['contamination_level'] = one_of(data['contamination_level'], 'contamination_level', LEVELS)
    if 'officer_notes' in data:
        out['officer_notes'] = text(data['officer_notes'], 'officer_notes', 500, required=False) or ''
    if 'photos' in data:
        photos = data['photos']
        if not isinstance(photos, list):
            fail(400, 'BAD_TYPE', 'photos must be a list of file names', 'photos')
        if len(photos) > 10:
            fail(400, 'BAD_VALUE', 'photos allows at most 10 file names', 'photos')
        out['photos'] = [text(p, 'photos', 100) for p in photos]
    return out


def find_log(deposit_id):
    doc = logs().find_one({'deposit_id': deposit_id}, {'_id': 0})
    if doc is None:
        fail(404, 'NOT_FOUND', 'Log not found for this deposit')
    return doc


@bp.post('/deposits/<int:deposit_id>/log')
@roles_required('officer', 'admin')
def create_log(deposit_id):
    data = clean(json_body())
    if 'contamination_level' not in data:
        fail(400, 'REQUIRED', 'contamination_level is required', 'contamination_level')
    check_deposit(deposit_id)
    doc = {'deposit_id': deposit_id, 'officer_notes': '', 'photos': [], **data,
           'created_at': datetime.now().isoformat(timespec='seconds')}
    logs().insert_one(dict(doc))   # duplicate -> 409 (errors.py)
    return doc, 201


@bp.get('/deposits/<int:deposit_id>/log')
@roles_required('officer', 'admin')
def read_log(deposit_id):
    check_deposit(deposit_id)
    return find_log(deposit_id)


@bp.put('/deposits/<int:deposit_id>/log')
@roles_required('officer', 'admin')
def update_log(deposit_id):
    data = clean(json_body())
    if not data:
        fail(400, 'REQUIRED', 'Send at least one of: ' + ', '.join(FIELDS))
    check_deposit(deposit_id)
    if logs().update_one({'deposit_id': deposit_id}, {'$set': data}).matched_count == 0:
        fail(404, 'NOT_FOUND', 'Log not found for this deposit')
    return find_log(deposit_id)


@bp.delete('/deposits/<int:deposit_id>/log')
@roles_required('admin')
def delete_log(deposit_id):
    check_deposit(deposit_id)
    if logs().delete_one({'deposit_id': deposit_id}).deleted_count == 0:
        fail(404, 'NOT_FOUND', 'Log not found for this deposit')
    return {'message': 'Log deleted', 'deposit_id': deposit_id}
