# Verification record

Date: 2026-12-26 (local work session). All actions took place in the working copy. No training was run and no model weights were saved or changed.

## Environment

- Python 3.12.16, macOS arm64.
- Flask 3.1.3; Flask-SQLAlchemy 3.1.1; Werkzeug 3.1.9.
- TensorFlow 2.22.1; Keras 3.16.0; NumPy 2.2.6; Pillow 13.0.0.
- python-dotenv 1.2.2; SQLAlchemy 2.1.10; h5py 3.14.0; protobuf 7.37.1.
- Test/training tooling: pytest 9.0.3; pandas 2.3.3; scikit-learn 1.8.0; matplotlib 3.10.8; seaborn 0.13.2.

## Results

- Static Python AST parse: passed for all project and test `.py` sources.
- Automated suite: 13 passed. Tests use generated images and temporary SQLite databases.
- Actual local HTTP startup: `/login` returned 200; Flask debug was false; test database was temporary.
- Saved HDF5 model: loaded successfully under TensorFlow 2.22.1/Keras 3.16.0; input `(None, 224, 224, 3)`, output `(None, 7)`.
- Actual inference: synthetic RGBA image submitted through the upload route returned HTTP 200 and one of the seven labels; private image route returned 200. This is a pipeline smoke test, not an accuracy result.
- Groq: a minimal synthetic text prompt returned HTTP 200 and nonempty content through the repaired chat route. No image or patient data was sent.
- Existing copied SQLite database: ORM SELECTs over all mapped User and ScanHistory columns succeeded; 3 user and 34 scan rows observed. No write was performed.
- Dataset split logic: 10,015 images and 7,470 lesion IDs; deterministic grouped partitions had 7,056 train, 1,488 validation, and 1,471 test images, all seven classes represented in each, and zero lesion-ID overlap. This did not evaluate the existing model.
- Existing root model SHA-256 at copy verification: `a8336e235d409165be9f57e3fc8382bc8246e4c4b76958ec2ee849ca1e896fc1`.
- `pip-audit`: one Pillow finding, CVE-2026-137940, no fix version listed at scan time. Current route accepts JPEG/PNG only and does not use `ImageMath`; see `SECURITY.md`.

## Not verified

No browser automation was run. No production WSGI deployment, TLS setup, rate limiting, deletion retention policy, model accuracy, calibration, or clinical generalization was evaluated. The existing weights' training provenance and test-set separation remain unknown. The legacy Keras HDF5 config emits an advisory `input_shape` warning on load, but loading and inference succeeded.
