import os
import importlib
from datetime import date, datetime
from decimal import Decimal

from dotenv import load_dotenv
load_dotenv()

from flask import Flask
from flask.json.provider import DefaultJSONProvider

import db
import errors


class Provider(DefaultJSONProvider):
    sort_keys = False

    @staticmethod
    def default(o):
        if isinstance(o, Decimal):
            return str(o)               # money is always a string
        if isinstance(o, (datetime, date)):
            return o.isoformat()        # ISO 8601
        return DefaultJSONProvider.default(o)


BLUEPRINTS = ['auth', 'customers', 'staff', 'drop_points', 'waste_categories',
              'waste_types', 'prices', 'deposits', 'withdrawals', 'logs',
              'reports', 'audit']


def create_app():
    app = Flask(__name__)
    app.json = Provider(app)
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-only-change-me')
    errors.register(app)
    app.teardown_appcontext(db.close_db)

    for name in BLUEPRINTS:
        app.register_blueprint(importlib.import_module(f'blueprints.{name}').bp)

    @app.get('/health')
    def health():
        out = {'api': 'ok', 'mysql': 'down'}
        try:
            db.query('SELECT 1 AS ok', one=True)
            out['mysql'] = 'ok'
        except Exception as e:
            app.logger.error('health: %s', e)
        return out, (200 if out['mysql'] == 'ok' else 503)

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000)