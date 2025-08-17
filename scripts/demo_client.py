import json
import os
import requests

API = os.getenv("API_URL", "http://localhost:8000")


def train():
    with open(os.path.join(os.path.dirname(__file__), "sample_kb.json"), "r", encoding="utf-8") as f:
        data = json.load(f)
    r = requests.post(f"{API}/train", json=data, timeout=30)
    print("Train:", r.status_code, r.text)


def ask():
    payload = {
        "channel": "web",
        "user_id": "demo-user",
        "text": "Where is my order #456?",
        "metadata": {"locale": "en"}
    }
    r = requests.post(f"{API}/message", json=payload, timeout=30)
    print("Message:", r.status_code, r.text)


if __name__ == "__main__":
    train()
    ask()
