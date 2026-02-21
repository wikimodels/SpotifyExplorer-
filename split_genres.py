import json
import shutil
import os

source_file = 'D:\\GitHub\\SpotifyExplorer-\\spotify-genres.json'
backup_file = 'D:\\GitHub\\SpotifyExplorer-\\spotify-genres.backup.json'

# Backup original
shutil.copyfile(source_file, backup_file)

with open(source_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

CHUNK_SIZE = 25
new_data = {}

for key, subgenres in data.items():
    if len(subgenres) <= CHUNK_SIZE:
        new_data[key] = subgenres
    else:
        for i in range(0, len(subgenres), CHUNK_SIZE):
            chunk = subgenres[i:i + CHUNK_SIZE]
            chunk_num = (i // CHUNK_SIZE) + 1
            new_key = f"{key} {chunk_num}"
            new_data[new_key] = chunk

with open(source_file, 'w', encoding='utf-8') as f:
    json.dump(new_data, f, indent=2, ensure_ascii=False)

print(f"JSON split completed! Original keys: {len(data)}, New keys: {len(new_data)}")
