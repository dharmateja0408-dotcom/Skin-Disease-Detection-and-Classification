"""Plot a confusion matrix only from an actual evaluation predictions CSV."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay, confusion_matrix

ROOT = Path(__file__).resolve().parent
path = ROOT / 'artifacts' / 'evaluation_predictions.csv'
if not path.is_file():
    raise SystemExit('No recorded evaluation predictions. No confusion matrix was generated.')
frame = pd.read_csv(path)
classes = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc']
if not {'y_true', 'y_pred'}.issubset(frame.columns):
    raise SystemExit('Evaluation predictions need y_true and y_pred columns.')
actual = confusion_matrix(frame['y_true'], frame['y_pred'], labels=classes)
ConfusionMatrixDisplay(actual, display_labels=classes).plot(cmap='Blues', xticks_rotation=45)
plt.tight_layout(); plt.savefig(ROOT / 'artifacts' / 'evaluation_confusion_matrix.png', dpi=180)
