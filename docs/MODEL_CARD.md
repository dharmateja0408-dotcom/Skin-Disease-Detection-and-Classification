# Model card: HAM10000 seven-class CNN

## Intended use

Experimental classification of dermoscopic images into `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, or `vasc`. Not intended for diagnosis, triage, or treatment decisions.

## Architecture observed in the supplied HDF5 metadata

Input `(224, 224, 3)`; Conv2D(32, 3×3, ReLU), max pooling; Conv2D(64, 3×3, ReLU), max pooling; flatten; Dense(128, ReLU); dropout 0.5; Dense(7, softmax). The HDF5 metadata identifies TensorFlow/Keras 2.13.1. The unchanged file was successfully loaded with TensorFlow 2.22.1/Keras 3.16.0 and inferred against a synthetic image in this working copy. This does not establish clinical accuracy or evaluation performance.

## Preprocessing

Accepted JPEG/PNG content is decoded, EXIF orientation is applied, converted to RGB, resized to 224×224, cast to float32, and scaled by 1/255. The training pipeline uses RGB, 224×224, and the same scale.

## Performance and limitations

No verified independent evaluation result is supplied here. Historical PNG charts are not accepted as evidence. The provenance of the supplied weights and whether their original training split was lesion-independent are unknown. Softmax outputs are uncalibrated. HAM10000 consists of dermoscopic lesions and does not establish performance on consumer photographs or across clinical populations.

## Weights

The root model file is local-only and excluded from Git because of its size. Verify its provenance and rights before redistribution. The empty `models/skin_model.h5` duplicate is not a usable model.

## Provenance, rights, and local model supply

The supplied model's origin, ownership, training provenance, and redistribution rights are not established. No model license or authorized download location is documented. The weights are excluded from Git. Do not redistribute them unless the rights holder and applicable permission have been established.

To run locally, obtain a model file from a source you are authorized to use and place it at `skin_model.h5` in the project root, or set `SKIN_MODEL_PATH` in the local environment to the authorized file's path. The application reports a model-loading error if a usable model is not available; it must not substitute a fabricated prediction. The documented SHA-256 identifies the supplied local file only and does not establish provenance or rights.
