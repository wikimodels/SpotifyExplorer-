import json
import math
from pathlib import Path

def main():
    backup_file = Path("spotify-genres.backup.json")
    target_file = Path("spotify-genres.json")

    with open(backup_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    new_data = {}
    
    for category, genres in data.items():
        if len(genres) <= 10:
             # Already a small chunk, but we'll probably just append ' 1' for consistency
             # Let's see - user mentioned "Jazz 1", "Jazz 2", etc.
             num_chunks = math.ceil(len(genres) / 10)
             for i in range(num_chunks):
                 chunk = genres[i*10 : (i+1)*10]
                 new_data[f"{category} {i+1}"] = chunk
        else:
             num_chunks = math.ceil(len(genres) / 10)
             for i in range(num_chunks):
                 chunk = genres[i*10 : (i+1)*10]
                 new_data[f"{category} {i+1}"] = chunk

    with open(target_file, "w", encoding="utf-8") as f:
        json.dump(new_data, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    main()
