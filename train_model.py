"""Train a new candidate with deterministic lesion-level train/validation/test groups.

This script never overwrites the existing skin_model.h5. It is intentionally not
run by the project recovery smoke tests.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import GroupShuffleSplit
from tensorflow.keras import Sequential
from tensorflow.keras.layers import Conv2D, Dense, Dropout, Flatten, MaxPooling2D
from tensorflow.keras.preprocessing.image import ImageDataGenerator

ROOT = Path(__file__).resolve().parent
CLASS_ORDER = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc']


def grouped_partitions(frame, seed=2026):
    groups = frame['lesion_id'].astype(str)
    first = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=seed)
    train_idx, remainder_idx = next(first.split(frame, frame['dx'], groups))
    remainder = frame.iloc[remainder_idx].reset_index(drop=True)
    second = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=seed + 1)
    val_local, test_local = next(second.split(remainder, remainder['dx'], remainder['lesion_id'].astype(str)))
    parts = (frame.iloc[train_idx].copy(), remainder.iloc[val_local].copy(), remainder.iloc[test_local].copy())
    lesion_sets = [set(part['lesion_id'].astype(str)) for part in parts]
    if any(lesion_sets[i] & lesion_sets[j] for i in range(3) for j in range(i + 1, 3)):
        raise RuntimeError('Lesion leakage detected across partitions.')
    for name, part in zip(('train', 'validation', 'test'), parts):
        missing = set(CLASS_ORDER) - set(part['dx'])
        if missing:
            raise RuntimeError(f'{name} partition is missing classes: {sorted(missing)}')
    return parts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--metadata', type=Path, default=ROOT / 'HAM10000_metadata.csv')
    parser.add_argument('--images', type=Path, default=ROOT / 'all_images')
    parser.add_argument('--output-model', type=Path, default=ROOT / 'skin_model_candidate.h5')
    parser.add_argument('--artifacts', type=Path, default=ROOT / 'artifacts')
    parser.add_argument('--epochs', type=int, default=10)
    parser.add_argument('--seed', type=int, default=2026)
    args = parser.parse_args()
    if args.output_model.exists():
        raise SystemExit(f'Refusing to overwrite existing output: {args.output_model}')
    tf.keras.utils.set_random_seed(args.seed)
    data = pd.read_csv(args.metadata)
    required = {'image_id', 'lesion_id', 'dx'}
    if not required.issubset(data.columns):
        raise SystemExit(f'Metadata must include columns: {sorted(required)}')
    if set(data['dx']) != set(CLASS_ORDER):
        raise SystemExit('Metadata class set differs from the expected seven classes.')
    label_counts = data.groupby('lesion_id')['dx'].nunique()
    if (label_counts > 1).any():
        raise SystemExit('Some lesion IDs have conflicting labels.')
    data['filename'] = data['image_id'].map(lambda name: str((args.images / f'{name}.jpg').resolve()))
    missing = [name for name in data['filename'] if not Path(name).is_file()]
    if missing:
        raise SystemExit(f'{len(missing)} metadata image files are missing.')
    train, validation, test = grouped_partitions(data, args.seed)
    generator = ImageDataGenerator(rescale=1.0 / 255.0)
    common = dict(x_col='filename', y_col='dx', target_size=(224, 224), color_mode='rgb',
                  class_mode='categorical', classes=CLASS_ORDER, batch_size=32, interpolation='bilinear')
    train_gen = generator.flow_from_dataframe(train, shuffle=True, seed=args.seed, **common)
    val_gen = generator.flow_from_dataframe(validation, shuffle=False, **common)
    test_gen = generator.flow_from_dataframe(test, shuffle=False, **common)
    model = Sequential([
        tf.keras.Input(shape=(224, 224, 3)),
        Conv2D(32, (3, 3), activation='relu'), MaxPooling2D(2, 2),
        Conv2D(64, (3, 3), activation='relu'), MaxPooling2D(2, 2),
        Flatten(), Dense(128, activation='relu'), Dropout(0.5), Dense(7, activation='softmax'),
    ])
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
    history = model.fit(train_gen, validation_data=val_gen, epochs=args.epochs)
    args.output_model.parent.mkdir(parents=True, exist_ok=True)
    model.save(args.output_model)
    probabilities = model.predict(test_gen, verbose=1)
    predicted = np.argmax(probabilities, axis=1)
    actual = test_gen.classes
    args.artifacts.mkdir(parents=True, exist_ok=True)
    metrics = {
        'seed': args.seed,
        'split_unit': 'lesion_id',
        'counts': {'train': len(train), 'validation': len(validation), 'test': len(test)},
        'test_report': classification_report(actual, predicted, labels=range(7), target_names=CLASS_ORDER,
                                             output_dict=True, zero_division=0),
        'confusion_matrix': confusion_matrix(actual, predicted, labels=range(7)).tolist(),
        'class_order': CLASS_ORDER,
    }
    (args.artifacts / 'evaluation.json').write_text(json.dumps(metrics, indent=2) + '\n', encoding='utf-8')
    (args.artifacts / 'training_history.json').write_text(json.dumps(history.history, indent=2) + '\n', encoding='utf-8')
    test.assign(y_true=[CLASS_ORDER[i] for i in actual], y_pred=[CLASS_ORDER[i] for i in predicted]).to_csv(
        args.artifacts / 'evaluation_predictions.csv', index=False)
    (args.artifacts / 'class_order.json').write_text(json.dumps(CLASS_ORDER, indent=2) + '\n', encoding='utf-8')
    print(f'Candidate saved to {args.output_model}; genuine held-out lesion-grouped metrics saved under {args.artifacts}.')


if __name__ == '__main__':
    main()
