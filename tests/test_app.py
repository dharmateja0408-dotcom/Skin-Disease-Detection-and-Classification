import io

import pytest
from PIL import Image

from app import ScanHistory, User, db
from conftest import csrf_from, image_bytes, register_and_login


def test_signup_login_logout_and_csrf(client):
    response = client.get('/dashboard')
    assert response.status_code == 302
    response = client.get('/signup')
    assert response.status_code == 200
    response = client.post('/signup', data={'username': 'no-token', 'email': 'n@example.test', 'password': 'long-test-password'})
    assert response.status_code == 400
    register_and_login(client)
    assert client.get('/dashboard').status_code == 200
    page = client.get('/dashboard')
    response = client.post('/logout', data={'_csrf_token': csrf_from(page)})
    assert response.status_code == 302
    assert client.get('/dashboard').status_code == 302


def test_invalid_credentials(client):
    register_and_login(client)
    page = client.get('/dashboard')
    client.post('/logout', data={'_csrf_token': csrf_from(page)})
    login = client.get('/login')
    response = client.post('/login', data={
        '_csrf_token': csrf_from(login), 'username': 'auditor', 'password': 'incorrect-password'
    })
    assert response.status_code == 401


@pytest.mark.parametrize(('mode', 'fmt'), [('RGB', 'JPEG'), ('RGB', 'PNG'), ('L', 'PNG'), ('RGBA', 'PNG')])
def test_prediction_preprocesses_supported_images(client, app, mode, fmt):
    register_and_login(client)
    page = client.get('/dashboard')
    token = csrf_from(page)
    response = client.post('/predict', data={
        'image': (io.BytesIO(image_bytes(mode, fmt)), 'upload.' + fmt.lower())
    }, headers={'X-CSRF-Token': token}, content_type='multipart/form-data')
    assert response.status_code == 200
    body = response.get_json()
    assert body['class_code'] == 'nv'
    assert body['disease'].endswith('(nv)')
    assert body['confidence'] == pytest.approx(0.75)
    model = app.extensions['skin_model']
    assert model.last_shape == (1, 224, 224, 3)
    assert 0 <= model.last_range[0] <= model.last_range[1] <= 1
    image_response = client.get(body['image_url'])
    assert image_response.status_code == 200
    with app.app_context():
        assert ScanHistory.query.count() == 1


def test_rejects_unsupported_and_corrupt_images(client):
    register_and_login(client)
    token = csrf_from(client.get('/dashboard'))
    for payload, filename, expected in [(image_bytes('RGB', 'GIF'), 'x.gif', 415), (b'not an image', 'broken.png', 400)]:
        response = client.post('/predict', data={'image': (io.BytesIO(payload), filename)},
                               headers={'X-CSRF-Token': token}, content_type='multipart/form-data')
        assert response.status_code == expected


def test_upload_limit(client):
    register_and_login(client)
    token = csrf_from(client.get('/dashboard'))
    response = client.post('/predict', data={'image': (io.BytesIO(b'x' * (8 * 1024 * 1024 + 1)), 'large.png')},
                           headers={'X-CSRF-Token': token}, content_type='multipart/form-data')
    assert response.status_code == 413


def test_model_unavailable_never_returns_fake_prediction(client, app):
    register_and_login(client)
    app.extensions['skin_model'] = None
    token = csrf_from(client.get('/dashboard'))
    response = client.post('/predict', data={'image': (io.BytesIO(image_bytes()), 'image.png')},
                           headers={'X-CSRF-Token': token}, content_type='multipart/form-data')
    assert response.status_code == 503
    assert 'no prediction was made' in response.get_json()['error'].lower()
    with app.app_context():
        assert ScanHistory.query.count() == 0


def test_scan_images_and_history_are_user_scoped(client, app):
    register_and_login(client, 'first-user')
    token = csrf_from(client.get('/dashboard'))
    result = client.post('/predict', data={'image': (io.BytesIO(image_bytes()), 'scan.png')},
                         headers={'X-CSRF-Token': token}, content_type='multipart/form-data').get_json()
    scan_url = result['image_url']
    client.get('/dashboard')
    token = csrf_from(client.get('/dashboard'))
    client.post('/logout', data={'_csrf_token': token})
    register_and_login(client, 'second-user')
    assert client.get(scan_url).status_code == 404
    page = client.get('/dashboard')
    assert b'No scans saved yet' in page.data


def test_chat_missing_key_is_explicit(client):
    register_and_login(client)
    page = client.get('/dashboard')
    response = client.post('/api/chat', json={'history': [{'role': 'user', 'content': 'hello'}]},
                           headers={'X-CSRF-Token': csrf_from(page)})
    assert response.status_code == 503
    assert 'no api key' in response.get_json()['error'].lower()


def test_private_uploads_are_not_available_from_public_static_route(client, app):
    from pathlib import Path
    root = Path(app.root_path) / 'static' / 'uploads'
    existing = next(root.glob('*.jpg'), None)
    if existing is None:
        pytest.skip('No legacy upload fixture exists in the working copy.')
    assert client.get('/static/uploads/' + existing.name).status_code == 404


def test_delete_scan_removes_private_image_and_record(client, app):
    from pathlib import Path
    register_and_login(client)
    token = csrf_from(client.get('/dashboard'))
    response = client.post('/predict', data={'image': (io.BytesIO(image_bytes()), 'scan.png')},
                           headers={'X-CSRF-Token': token}, content_type='multipart/form-data')
    scan_url = response.get_json()['image_url']
    with app.app_context():
        scan = ScanHistory.query.one()
        image_path = Path(app.config['UPLOAD_FOLDER']) / scan.image_path
        scan_id = scan.id
        assert image_path.is_file()
    page = client.get('/dashboard')
    response = client.post(f'/scans/{scan_id}/delete', data={'_csrf_token': csrf_from(page)})
    assert response.status_code == 302
    assert client.get(scan_url).status_code == 404
    assert not image_path.exists()
    with app.app_context():
        assert ScanHistory.query.count() == 0
