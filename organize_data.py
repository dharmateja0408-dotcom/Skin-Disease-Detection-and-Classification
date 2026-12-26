import pandas as pd
import os
import shutil

# Paths
metadata_path = 'HAM10000_metadata.csv'
data_dir = 'all_images/'  # Where your 10k images are sitting
base_dir = 'classified_data/' # Where the sorted folders will go

# Read CSV and get labels
df = pd.read_csv(metadata_path)
labels = df['dx'].unique()

# Create subfolders for each disease
for label in labels:
    os.makedirs(os.path.join(base_dir, label), exist_ok=True)

# Move images into their respective folders
print("Sorting images... this might take a minute.")
for index, row in df.iterrows():
    image_id = row['image_id'] + '.jpg'
    label = row['dx']
    source = os.path.join(data_dir, image_id)
    destination = os.path.join(base_dir, label, image_id)
    if os.path.exists(source):
        shutil.copy(source, destination)

print("Sorting Complete! Your data is ready for training.")