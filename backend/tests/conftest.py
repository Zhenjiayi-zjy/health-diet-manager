# -*- coding: utf-8 -*-
"""pytest 公共夹具：使用 SQLite 内存库隔离，不污染本地 diet.db。"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.environ['HDM_DATABASE_URI'] = 'sqlite:///:memory:'

import pytest  # noqa: E402
from app import create_app, db  # noqa: E402


@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, username, password='123456', email=None):
    return client.post('/api/register', json={'username': username, 'password': password, 'email': email})


def login(client, username, password='123456'):
    return client.post('/api/login', json={'username': username, 'password': password})


def auth_header(token):
    return {'Authorization': f'Bearer {token}'}
