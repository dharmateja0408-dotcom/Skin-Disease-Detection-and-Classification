# Skin Disease Detection and Classification

A local Flask research prototype that classifies dermoscopic images into the seven HAM10000 labels `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, and `vasc` using a small Keras CNN.

**This is an experimental image-classification tool, not a medical device or diagnosis.** The model has not been independently evaluated for this project copy, its softmax score is not calibrated, and its generalization to phone photographs, diverse skin tones, or clinical use is unknown. Do not use its output to make care decisions.

## Capabilities

- Signup, login, password hashing, and session-based access.
- JPEG and PNG upload with content verification, an 8 MB cap, RGB conversion, resize to 224×224, and normalization to `[0, 1]`.
- Seven-class prediction, per-user scan history, private image serving, and deletion of an individual scan and image.
- Optional general information chat through Groq. Chat text is sent to Groq; image files are not. Do not enter personal or medical information in chat.
- Lesion-grouped training/evaluation code that writes a new candidate model and measured artifacts without overwriting `skin_model.h5`.

Uploaded images and scan records are stored locally and remain until deleted. New images are kept under the Flask instance directory rather than the public static directory. The existing SQLite database and old static uploads from the supplied project are retained in the working copy; they are excluded from Git.

## Requirements

Python 3.12 with TensorFlow 2.22.1 was used to load and run the supplied HDF5 model, whose metadata identifies TensorFlow/Keras 2.13.1. Dependencies are pinned in `requirements.txt`. Training and chart-generation dependencies are in `requirements-training.txt`. On Apple Silicon use macOS 12 or newer for the TensorFlow arm64 wheel.

```sh
python3.12 -m venv .venv312
source .venv312/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set a unique `FLASK_SECRET_KEY` in `.env`. Add a Groq key only if chat is wanted. Never commit `.env`. Place an authorized `skin_model.h5` in the project root or set `SKIN_MODEL_PATH` to its location. The model weights are intentionally excluded from public Git; no authorized hosted download URL is available in this project. Obtain the file only from a rights-cleared maintainer/source, place it at the configured path, and verify it with `shasum -a 256 skin_model.h5` against `a8336e235d409165be9f57e3fc8382bc8246e4c4b76958ec2ee849ca1e896fc1` for this supplied model. Confirm provenance and licensing before distribution.

## Run locally

```sh
python app.py
```

Open `http://127.0.0.1:5000`. The app creates its configured SQLite tables on first direct startup. For an isolated smoke-test database, set `DATABASE_URL` to a new SQLite path before launching. Use HTTPS and set `FLASK_COOKIE_SECURE=true` when deployed behind TLS. Do not use Flask's development server for production deployment.

## Tests

```sh
python -m pip install -r requirements-training.txt
pytest -q
```

The automated tests use temporary databases and generated synthetic image bytes; they do not train a model or send images to Groq. The existing model has also been loaded and used for a synthetic-image smoke inference in the current environment.

## Training and evaluation

The training script uses deterministic lesion-level train, validation, and test partitions and checks that lesion IDs do not cross partitions. It reports metrics only after it actually trains and evaluates. It refuses to overwrite an existing output model. Training is intentionally not part of application smoke testing.

```sh
python -m pip install -r requirements-training.txt
python train_model.py --output-model artifacts/skin_model_candidate.h5
python generate_graphs.py
python generate_matrix.py
```

The current project copy does not establish that the existing `skin_model.h5` was trained without exposure to a held-out test set. Do not use its outputs or the historical PNG charts as evidence of accuracy. Existing chart files are preserved but are not verified evaluation results.

## Project map

- `app.py` — Flask routes, SQLAlchemy models, model loading, upload and inference, chat.
- `templates/`, `static/` — UI.
- `train_model.py` — group-separated training and measured evaluation.
- `generate_graphs.py`, `generate_matrix.py` — plots from recorded artifacts only.
- `tests/` — isolated app, auth, database, upload, privacy, and error-path tests.
- `docs/ARCHITECTURE.md`, `docs/MODEL_CARD.md`, `docs/DATASET_ATTRIBUTION.md` — design and provenance notes.

## Privacy and security notes

The application is for local research use. Account records, scan history, and uploaded images are sensitive. Keep the SQLite database and upload directory private, use a strong local secret, and use TLS in any deployment. Groq chat is optional and sends entered chat text to that external service. The app does not send images to Groq. Review the Groq service terms and privacy requirements before enabling it for users.

## License and third-party materials

The MIT License in [`LICENSE`](LICENSE) applies only to original project materials owned by the project author. External dependencies and third-party assets retain their respective licenses; see [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md). HAM10000 dataset files are not included or relicensed. The existing trained model weights are excluded, and their redistribution permission has not been established. The MIT license grants no rights to excluded datasets, model weights, or third-party materials.
