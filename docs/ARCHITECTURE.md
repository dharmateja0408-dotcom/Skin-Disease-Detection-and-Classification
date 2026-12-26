# Architecture

The app is a single-process Flask/Jinja application. Flask routes call SQLAlchemy models backed by SQLite. The saved Keras CNN is loaded at application creation (TensorFlow 2.22.1/Keras 3.16.0 in the verified environment) and shape-checked for `(224, 224, 3)` input and seven outputs. Prediction converts accepted JPEG/PNG content to RGB, resizes to 224×224, divides pixel values by 255, calls the model, and persists the top category and score.

A user's scan history is filtered by session user ID. Images are stored in an instance-local private directory with random UUID filenames. The authenticated image route checks scan ownership before serving. A CSRF token is required for state-changing requests. Account passwords use Werkzeug password hashing. Groq is called only for chat and receives text messages, not uploaded images.

The current local environment should use `FLASK_COOKIE_SECURE=true` only over HTTPS. `app.py` disables debug mode. The built-in Flask server is for local development only.
