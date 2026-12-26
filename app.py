from __future__ import annotations

import hmac
import json
import urllib.error
import urllib.request
import io
import os
import uuid
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from flask_sqlalchemy import SQLAlchemy
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env', override=False)

CLASSES = ('akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc')
DISEASE_LABELS = {
    'akiec': 'Actinic keratoses and intraepithelial carcinoma (akiec)',
    'bcc': 'Basal cell carcinoma (bcc)',
    'bkl': 'Benign keratosis-like lesions (bkl)',
    'df': 'Dermatofibroma (df)',
    'mel': 'Melanoma (mel)',
    'nv': 'Melanocytic nevi (nv)',
    'vasc': 'Vascular lesions (vasc)',
}
ALLOWED_FORMATS = {'JPEG', 'PNG'}
IMAGE_SIZE = (224, 224)
MAX_UPLOAD_BYTES = 8 * 1024 * 1024

# Retain the original table names so an existing compatible SQLite database remains readable.
db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class ScanHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False, index=True)
    disease = db.Column(db.String(100), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    image_path = db.Column(db.String(200), nullable=False)
    date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('FLASK_SECRET_KEY'),
        SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL', 'sqlite:///skin_disease.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES,
        UPLOAD_FOLDER=os.environ.get('SKIN_UPLOAD_FOLDER', str(Path(app.instance_path) / 'private_uploads')),
        MODEL_PATH=os.environ.get('SKIN_MODEL_PATH', str(ROOT / 'skin_model.h5')),
        LOAD_MODEL=True,
        GROQ_API_KEY=os.environ.get('GROQ_API_KEY', ''),
        GROQ_MODEL=os.environ.get('GROQ_MODEL', 'openai/gpt-oss-20b'),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('FLASK_COOKIE_SECURE', '').lower() in {'1', 'true', 'yes'},
        PERMANENT_SESSION_LIFETIME=60 * 60 * 8,
    )
    if test_config:
        app.config.update(test_config)
    model_path = Path(app.config['MODEL_PATH'])
    app.config['MODEL_PATH'] = str(model_path if model_path.is_absolute() else ROOT / model_path)
    if not app.config.get('SECRET_KEY'):
        raise RuntimeError('FLASK_SECRET_KEY must be set in the local environment.')

    Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(app.config['UPLOAD_FOLDER'], 0o700)
    except OSError:
        app.logger.warning('Could not restrict upload directory permissions.')
    db.init_app(app)

    app.extensions['skin_model'] = None
    app.extensions['skin_model_error'] = 'Model loading is disabled.'
    if app.config.get('LOAD_MODEL', True):
        try:
            import tensorflow as tf

            loaded = tf.keras.models.load_model(app.config['MODEL_PATH'], compile=False)
            input_shape = tuple(loaded.input_shape[1:])
            output_shape = tuple(loaded.output_shape[1:])
            if input_shape != (224, 224, 3) or output_shape != (7,):
                raise ValueError(f'Unexpected model shapes: input={input_shape}, output={output_shape}')
            app.extensions['skin_model'] = loaded
            app.extensions['skin_model_error'] = None
            app.logger.info('Skin classification model loaded and shape-checked.')
        except Exception as exc:
            # Do not include paths, exception details, or credentials in a user-facing response.
            app.extensions['skin_model_error'] = type(exc).__name__
            app.logger.exception('Skin classification model failed to load.')

    @app.before_request
    def csrf_protection():
        if request.path.startswith('/static/uploads/'):
            # Legacy uploads are protected by the authenticated scan-image route.
            abort(404)
        if '_csrf_token' not in session:
            session['_csrf_token'] = uuid.uuid4().hex
        g.csrf_token = session['_csrf_token']
        if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            supplied = request.headers.get('X-CSRF-Token') or request.form.get('_csrf_token', '')
            if not supplied or not hmac.compare_digest(str(supplied), str(session['_csrf_token'])):
                return jsonify(error='Request could not be verified. Reload the page and try again.'), 400

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if 'user_id' not in session:
                if request.path.startswith('/api/') or request.path == '/predict':
                    return jsonify(error='Authentication required.'), 401
                return redirect(url_for('login'))
            return view(*args, **kwargs)
        return wrapped

    @app.errorhandler(413)
    def request_too_large(_error):
        return jsonify(error='Image exceeds the 8 MB upload limit.'), 413

    @app.route('/')
    def index():
        return redirect(url_for('dashboard' if 'user_id' in session else 'login'))

    @app.route('/signup', methods=['GET', 'POST'])
    def signup():
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            if not username or len(username) > 50 or not email or len(email) > 100 or len(password) < 10:
                flash('Enter a valid username and email. Passwords must be at least 10 characters.')
                return render_template('signup.html'), 400
            if User.query.filter((User.username == username) | (User.email == email)).first():
                flash('Username or email is already registered.')
                return render_template('signup.html'), 409
            db.session.add(User(username=username, email=email, password_hash=generate_password_hash(password)))
            db.session.commit()
            flash('Account created. Please sign in.')
            return redirect(url_for('login'))
        return render_template('signup.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            user = User.query.filter_by(username=username).first()
            if user and check_password_hash(user.password_hash, password):
                session.clear()
                session['user_id'] = user.id
                session['username'] = user.username
                session['_csrf_token'] = uuid.uuid4().hex
                return redirect(url_for('dashboard'))
            flash('Invalid username or password.')
            return render_template('login.html'), 401
        return render_template('login.html')

    @app.route('/logout', methods=['POST'])
    @login_required
    def logout():
        session.clear()
        return redirect(url_for('login'))

    @app.route('/dashboard')
    @login_required
    def dashboard():
        scans = ScanHistory.query.filter_by(user_id=session['user_id']).order_by(ScanHistory.date.desc()).all()
        return render_template('dashboard.html', username=session.get('username', ''), scans=scans)

    @app.route('/predict', methods=['POST'])
    @login_required
    def predict():
        model = current_app.extensions.get('skin_model')
        if model is None:
            return jsonify(error='The classification model is unavailable. No prediction was made.'), 503
        uploaded = request.files.get('image')
        if uploaded is None or not uploaded.filename:
            return jsonify(error='Choose a JPEG or PNG image.'), 400
        if not secure_filename(uploaded.filename):
            return jsonify(error='Invalid filename.'), 400
        try:
            raw = uploaded.read(MAX_UPLOAD_BYTES + 1)
            if len(raw) > MAX_UPLOAD_BYTES:
                return jsonify(error='Image exceeds the 8 MB upload limit.'), 413
            with Image.open(io.BytesIO(raw)) as check_image:
                if check_image.format not in ALLOWED_FORMATS:
                    return jsonify(error='Only JPEG and PNG images are supported.'), 415
                if check_image.width * check_image.height > 20_000_000:
                    return jsonify(error='Image dimensions are too large to process safely.'), 413
                check_image.verify()
            with Image.open(io.BytesIO(raw)) as image:
                image = ImageOps.exif_transpose(image).convert('RGB').resize(IMAGE_SIZE, Image.Resampling.LANCZOS)
                batch = (np.asarray(image, dtype='float32') / 255.0)[None, ...]
                normalized_image = io.BytesIO()
                image.save(normalized_image, format='JPEG', quality=90, optimize=True)
                normalized_bytes = normalized_image.getvalue()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
            return jsonify(error='The uploaded file is not a valid supported image.'), 400

        try:
            scores = np.asarray(model.predict(batch, verbose=0))[0]
            if scores.shape != (len(CLASSES),) or not np.isfinite(scores).all():
                raise ValueError('Invalid model output.')
            class_index = int(__import__('numpy').argmax(scores))
            confidence = float(scores[class_index])
            if not 0.0 <= confidence <= 1.0:
                raise ValueError('Invalid model confidence.')
        except Exception:
            current_app.logger.exception('Model inference failed.')
            return jsonify(error='The model could not analyze this image. No prediction was saved.'), 503

        stored_name = f'{uuid.uuid4().hex}.jpg'
        upload_path = Path(current_app.config['UPLOAD_FOLDER']) / stored_name
        try:
            upload_path.write_bytes(normalized_bytes)
            os.chmod(upload_path, 0o600)
            scan = ScanHistory(
                user_id=session['user_id'],
                image_path=stored_name,
                disease=DISEASE_LABELS[CLASSES[class_index]],
                confidence=confidence,
            )
            db.session.add(scan)
            db.session.commit()
        except Exception:
            db.session.rollback()
            upload_path.unlink(missing_ok=True)
            current_app.logger.exception('Could not save scan history.')
            return jsonify(error='The scan result could not be saved.'), 500
        return jsonify(
            disease=scan.disease,
            class_code=CLASSES[class_index],
            confidence=confidence,
            image_url=url_for('scan_image', scan_id=scan.id),
        )

    def resolve_scan_file(scan: ScanHistory) -> Path | None:
        private_root = Path(current_app.config['UPLOAD_FOLDER']).resolve()
        stored_name = Path(scan.image_path)
        if stored_name.name == scan.image_path and stored_name.name not in {'', '.', '..'}:
            candidate = (private_root / stored_name.name).resolve()
            if private_root in candidate.parents:
                return candidate
        # Existing rows point into the old static/uploads folder. Keep records readable
        # through this authenticated route, while blocking anonymous static access.
        legacy_root = (ROOT / 'static' / 'uploads').resolve()
        legacy = Path(scan.image_path)
        candidate = (legacy if legacy.is_absolute() else ROOT / legacy).resolve()
        if legacy_root in candidate.parents:
            return candidate
        return None

    @app.route('/scan-image/<int:scan_id>')
    @login_required
    def scan_image(scan_id: int):
        scan = ScanHistory.query.filter_by(id=scan_id, user_id=session['user_id']).first_or_404()
        path = resolve_scan_file(scan)
        if path is None or not path.is_file():
            abort(404)
        return send_file(path, mimetype='image/jpeg', conditional=True, max_age=0)

    @app.route('/scans/<int:scan_id>/delete', methods=['POST'])
    @login_required
    def delete_scan(scan_id: int):
        scan = ScanHistory.query.filter_by(id=scan_id, user_id=session['user_id']).first_or_404()
        path = resolve_scan_file(scan)
        db.session.delete(scan)
        db.session.commit()
        if path is not None:
            path.unlink(missing_ok=True)
        flash('Scan and stored image deleted.')
        return redirect(url_for('dashboard'))

    @app.route('/api/chat', methods=['POST'])
    @login_required
    def chat():
        api_key = current_app.config.get('GROQ_API_KEY', '').strip()
        if not api_key:
            return jsonify(error='Chat is unavailable because no API key is configured.'), 503
        data = request.get_json(silent=True)
        history = data.get('history') if isinstance(data, dict) else None
        if not isinstance(history, list) or not history or len(history) > 20:
            return jsonify(error='Provide a valid chat history.'), 400
        messages = []
        for item in history[-12:]:
            if not isinstance(item, dict) or item.get('role') not in {'user', 'assistant'} or not isinstance(item.get('content'), str):
                return jsonify(error='Invalid chat message.'), 400
            content = item['content'].strip()
            if not content or len(content) > 2000:
                return jsonify(error='Chat messages must contain 1 to 2000 characters.'), 400
            messages.append({'role': item['role'], 'content': content})
        if messages[-1]['role'] != 'user':
            return jsonify(error='The latest chat message must be from the user.'), 400
        system_prompt = (
            'You are a general informational assistant for an experimental skin-lesion research app. '
            'Do not diagnose, prescribe treatment, or claim clinical validation. Encourage users to consult a qualified clinician.'
        )
        try:
            payload = json.dumps({
                'model': current_app.config['GROQ_MODEL'],
                'messages': [{'role': 'system', 'content': system_prompt}, *messages],
                'max_tokens': 500,
            }).encode('utf-8')
            req = urllib.request.Request(
                'https://api.groq.com/openai/v1/chat/completions',
                data=payload,
                headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json', 'User-Agent': 'SkinDetectAI/1.0'},
                method='POST',
            )
            with urllib.request.urlopen(req, timeout=20) as response:
                result = json.loads(response.read().decode('utf-8'))
            answer = result['choices'][0]['message'].get('content') or 'The assistant returned an empty response.'
            return jsonify(response=answer)
        except urllib.error.HTTPError as exc:
            current_app.logger.warning('Groq returned HTTP status %s.', exc.code)
            return jsonify(error='The chat service rejected the request. Check the configured key and model.'), 502
        except Exception as exc:
            current_app.logger.warning('Groq request failed (%s).', type(exc).__name__)
            return jsonify(error='The chat service is temporarily unavailable.'), 502

    @app.context_processor
    def inject_csrf_token():
        return {'csrf_token': lambda: getattr(g, 'csrf_token', '')}

    return app


app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', '5000')), debug=False)
