import requests
import json

def find_free_vision_and_image():
    url = "https://openrouter.ai/api/v1/models"
    response = requests.get(url)
    if response.status_code == 200:
        models = response.json()["data"]
        print("Suitable Free Models:")
        for m in models:
            mid = m["id"].lower()
            is_free = ":free" in mid or m.get("pricing", {}).get("prompt") == "0"
            if is_free:
                # Check for vision (input) or generation (output)
                # Usually based on 'architecture' or description, but let's check names first
                if any(k in mid for k in ["vision", "vl", "pixtral", "llava", "gemini", "llama-3.2-11b", "llama-3.2-90b"]):
                    print(f"VISION ID: {m['id']}")
                if "image" in mid or "dall" in m.get("name", "").lower() or "flux" in m.get("name", "").lower():
                    print(f"IMAGE ID: {m['id']}")
    else:
        print(f"Error: {response.status_code}")

if __name__ == "__main__":
    find_free_vision_and_image()
