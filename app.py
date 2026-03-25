from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import random
import uuid
import requests
from google import genai
from PIL import Image
import io

app = Flask(__name__)
CORS(app)

# --- CONFIGURATION ---
MOCK_MODE = False 

# Gemini API Key (for high-speed text)
GEMINI_API_KEY = "AIzaSyANynddxRN_3tgBfEpSP9kYTe0bEndYx1g"
# OpenAI API Key (for high-quality images)
OPENAI_API_KEY = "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"

# Initialize Gemini Client
client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """You are an intelligent assistant designed to solve user problems efficiently.
Understand the query clearly, respond in helpful answers using Markdown.
When providing code, ALWAYS wrap it in standard Markdown code blocks with the correct language identifier.
This allows for syntax highlighting and easy copying."""

def generate_image(prompt):
    """Generates an image using OpenAI DALL-E 3 (Reliable fallback)."""
    try:
        response = requests.post(
            "https://api.openai.com/v1/images/generations",
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "dall-e-3",
                "prompt": prompt,
                "n": 1,
                "size": "1024x1024"
            },
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        return data["data"][0]["url"]
    except Exception as e:
        print(f"Image Gen Error: {e}")
        return None

@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_message = data.get('message', '')

        if not user_message:
            return jsonify({"error": "No message provided"}), 400

        # --- IMAGE GENERATION DETECTION ---
        if user_message.lower().startswith("generate") or "image" in user_message.lower():
            img_url = generate_image(user_message)
            if img_url:
                return jsonify({
                    "type": "image",
                    "url": img_url,
                    "response": f"Generated an image for: '{user_message}'"
                })
            else:
                return jsonify({
                    "type": "text",
                    "response": "I tried to generate an image but hit a service limit. Please try again or rephrase your prompt."
                })

        # --- TEXT GENERATION (Gemini 2.5 Flash) ---
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=user_message,
            config={'system_instruction': SYSTEM_PROMPT}
        )

        bot_response = response.text
        return jsonify({"type": "text", "response": bot_response})

    except Exception as e:
        print(f"DEBUG ERROR: {e}")
        return jsonify({
            "type": "text", 
            "response": "I'm having a bit of trouble connecting to my brain. Please check the API key or try again in a moment."
        })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
