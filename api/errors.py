from decimal import Decimal, InvalidOperation
from flask import jsonify
from werkzeug.exceptions import HTTPException
from mysql.connector import errors as my
import pymongo.errors as mg


class ApiError(Exception):
    def __init__(self, status, code, msg, field=None):
        self.status, self.code, self.msg, self.field = status, code, msg, field


def fail(status, code, msg, field=None):
    raise ApiError(status, code, msg, field)


MY = {
  1062: (409, 'DUPLICATE', 'A unique value is already in use (username, phone number, or name already exists).'),
  1451: (409, 'IN_USE', 'Cannot delete: the record is still used by other tables.'),
  1452: (400, 'BAD_REFERENCE', 'The referenced id does not exist.'),
  3819: (400, 'RULE_VIOLATED', 'Value breaks a column rule (weight/price must be > 0, balance cannot be negative).'),
  1048: (400, 'REQUIRED', 'A required column is empty.'),
  1406: (400, 'TOO_LONG', 'Text is longer than the column allows.'),
  1264: (400, 'OUT_OF_RANGE', 'Number is outside the range of the column.'),
  1366: (400, 'BAD_TYPE', 'Value type does not match the column.'),
  1142: (403, 'DB_FORBIDDEN', 'The database user has no privilege for this operation.'),
  1205: (503, 'LOCK_TIMEOUT', 'The data is locked by another transaction, try again.'),
  1213: (503, 'DEADLOCK', 'A deadlock occurred, try again.'),
}
SP = {  # SIGNAL messages from procedures (errno 1644)
  'Insufficient balance': (409, 'INSUFFICIENT_BALANCE', 'Balance is not enough for this withdrawal.'),
  'Customer not found': (404, 'NOT_FOUND', 'Customer not found.'),
  'Invalid amount': (400, 'BAD_AMOUNT', 'Amount must be greater than 0.'),
  'Invalid price': (400, 'BAD_AMOUNT', 'Price must be greater than 0.'),
  'Waste type not found': (404, 'NOT_FOUND', 'Waste type not found.'),
}


def reply(status, code, msg, field=None):
    return jsonify({'error': msg, 'code': code, 'field': field}), status


def register(app):
    @app.errorhandler(ApiError)
    def _api(e):
        return reply(e.status, e.code, e.msg, e.field)

    @app.errorhandler(my.Error)
    def _my(e):
        app.logger.error('MySQL %s: %s', e.errno, e.msg)   # raw SQL text stays in the log
        if e.errno == 1644 and e.msg in SP:
            return reply(*SP[e.msg])
        if e.errno in MY:
            return reply(*MY[e.errno])
        if e.errno in (2002, 2003, 2006, 2013) or isinstance(e, (my.InterfaceError, my.OperationalError)):
            return reply(503, 'DB_DOWN', 'Cannot reach the database. Make sure MySQL is running.')
        return reply(500, 'DB_ERROR', 'Unexpected database error, see the server log.')

    @app.errorhandler(mg.DuplicateKeyError)
    def _dup(e):
        return reply(409, 'DUPLICATE', 'A log for this deposit already exists, use PUT to change it.')

    @app.errorhandler(mg.PyMongoError)
    def _mg(e):
        app.logger.error('Mongo: %s', e)
        return reply(503, 'MONGO_DOWN', 'Cannot reach MongoDB.')

    @app.errorhandler(404)
    def _404(e):
        return reply(404, 'NOT_FOUND', 'This endpoint does not exist.')

    @app.errorhandler(405)
    def _405(e):
        return reply(405, 'NOT_ALLOWED', 'This method is not allowed for this endpoint.')

    @app.errorhandler(HTTPException)
    def _http(e):
        return reply(e.code, 'HTTP_ERROR', e.description)

    @app.errorhandler(Exception)
    def _500(e):
        app.logger.exception(e)
        return reply(500, 'INTERNAL', 'Internal server error, details are in the log.')


def to_decimal(v, field, digits, places, positive=True):
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        fail(400, 'BAD_TYPE', f'{field} must be a number', field)
    try:
        d = Decimal(str(v).strip())
    except InvalidOperation:
        fail(400, 'BAD_TYPE', f'{field} is not a valid number', field)
    if not d.is_finite():
        fail(400, 'BAD_TYPE', f'{field} is not a valid number', field)
    if d.as_tuple().exponent < -places:
        fail(400, 'TOO_PRECISE', f'{field} allows at most {places} decimal places', field)
    if abs(d) >= Decimal(10) ** (digits - places):
        fail(400, 'OUT_OF_RANGE', f'{field} is too large', field)
    if positive and d <= 0:
        fail(400, 'RULE_VIOLATED', f'{field} must be greater than 0', field)
    return d
