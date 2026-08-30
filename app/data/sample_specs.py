import json
import os

def get_sample_specifications():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base_dir, "data", "gold_standard_dataset.json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [
        {
            "id": item["id"],
            "title": item["title"],
            "category": item["category"],
            "raw_text": item["raw_text"]
        }
        for item in data
    ]
