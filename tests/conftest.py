import io
import re

import pytest
from PIL import Image

from app import User, create_app, db


class PredictableModel:
    input_shape = (None, 224, 224, 3)
    output_shape = (None, 7)

    def __init__(self):
        self.last_shape = None
        self.last_range = None

    def predict(self, batch, verbose=0):
        import numpy as np
        self.last_shape = batch.shape
        self.last_range = (float(batch.min()), float(batch.max()))
        result = np.zeros((1, 7), dtype='float32')
        result[0, 5] = 0.75
        result[0, 2] = 0.25
        return result


def image_bytes(mode='RGB', fmt='PNG'):
    image = Image.new(mode, (32, 24), color=(120, 40, 20) if mode == 'RGB' else 120)
    stream = io.BytesIO()
    image.save(stream, format=fmt)
    return stream.getvalue()

def csrf_from(response):
    match = re.search(rb'<meta name="csrf-token" content="([^"]+)"', response.data)
    assert match, response.data[:300]
    return match.group(1).decode()


@pytest.fixture
def app(tmp_path):
    app = create_app({
        'TESTING': True,
        'SECRET_KEY': 'test-only-secret',
        'SQLALCHEMY_DATABASE_URI': f"sqlite:///{tmp_path / 'test.sqlite'}",
        'UPLOAD_FOLDER': str(tmp_path / 'private_uploads'),
        'LOAD_MODEL': False,
        'GROQ_API_KEY': '',
    })
    with app.app_context():
        db.create_all()
    app.extensions['skin_model'] = PredictableModel()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register_and_login(client, username='auditor'):
    response = client.get('/signup')
    token = csrf_from(response)
    response = client.post('/signup', data={
        '_csrf_token': token,
        'username': username,
        'email': f'{username}@example.test',
        'password': 'long-test-password',
    })
    assert response.status_code == 302
    response = client.get('/login')
    token = csrf_from(response)
    response = client.post('/login', data={
        '_csrf_token': token,
        'username': username,
        'password': 'long-test-password',
    })
    assert response.status_code == 302
