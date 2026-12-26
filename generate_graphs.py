"""Plot only recorded training history; never generate demonstration metrics."""
import json
from pathlib import Path
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
history_path = ROOT / 'artifacts' / 'training_history.json'
if not history_path.is_file():
    raise SystemExit('No recorded training history. Run the approved training pipeline first; no chart was generated.')
history = json.loads(history_path.read_text(encoding='utf-8'))
epochs = range(1, len(history.get('loss', [])) + 1)
if not epochs or 'accuracy' not in history or 'val_accuracy' not in history:
    raise SystemExit('Training history is incomplete; no chart was generated.')
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
axes[0].plot(epochs, history['accuracy'], label='Training')
axes[0].plot(epochs, history['val_accuracy'], label='Validation')
axes[0].set(title='Recorded accuracy', xlabel='Epoch', ylabel='Accuracy'); axes[0].legend()
axes[1].plot(epochs, history['loss'], label='Training')
axes[1].plot(epochs, history['val_loss'], label='Validation')
axes[1].set(title='Recorded loss', xlabel='Epoch', ylabel='Loss'); axes[1].legend()
fig.tight_layout(); fig.savefig(ROOT / 'artifacts' / 'training_history.png', dpi=180)
