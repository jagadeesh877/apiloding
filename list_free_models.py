import requests
import json

def list_free_models():
    url = "https://openrouter.ai/api/v1/models"
    response = requests.get(url)
    if response.status_code == 200:
        models = response.json()["data"]
        print("Free Models found:")
        for m in models:
            if ":free" in m["id"] or m.get("pricing", {}).get("prompt") == "0":
                print(f"ID: {m['id']} | Modalities: {m.get('output_modalities', [])}")
    else:
        print(f"Error: {response.status_code}")

if __name__ == "__main__":
    list_free_models()
