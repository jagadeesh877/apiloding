from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import requests

app = Flask(__name__)
CORS(app)

# --- CONFIGURATION ---
MOCK_MODE = False 

# OpenRouter API Key (for all services)
OPENROUTER_API_KEY = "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"

SYSTEM_PROMPT = """You are an intelligent assistant designed to solve user problems efficiently.
Understand the query clearly, respond in helpful answers using Markdown.
When providing code, ALWAYS wrap it in standard Markdown code blocks with the correct language identifier."""

import re

def generate_image(prompt):
    """Generates an image using OpenRouter (Gemini 2.5 Flash Image)."""
    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost:5000",
                "X-Title": "Aura AI Assistant"
            },
            json={
                "model": "google/gemini-2.5-flash-image",
                "messages": [{"role": "user", "content": f"Generate an image of: {prompt}"}],
                "max_tokens": 1000
            },
            timeout=120
        )
        
        if response.status_code != 200:
            print(f"OpenRouter Image API Error: {response.text}")
            return None
            
        data = response.json()
        
        if "choices" in data and len(data["choices"]) > 0:
            message = data["choices"][0].get("message", {})
            
            # 1. Check for 'image' field (Direct base64 output)
            image_data = message.get("image", {})
            if isinstance(image_data, dict) and image_data.get("data"):
                b64_data = image_data["data"]
                # Ensure it has the data URI prefix for the frontend
                if not b64_data.startswith("data:"):
                    return f"data:image/png;base64,{b64_data}"
                return b64_data

            # 2. Fallback: check content for markdown or raw URL
            content = message.get("content", "")
            if content:
                match = re.search(r'\((https?://[^\)]+)\)', content)
                if match: return match.group(1)
                
                match = re.search(r'https?://[^\s\a-z]+', content, re.IGNORECASE)
                if match: return match.group(0)

        return None
    except Exception as e:
        print(f"Image Gen Exception: {e}")
        return None

@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        if not data:
            return jsonify({"error": "No data provided"}), 400
            
        user_message = data.get('message', '')
        image_data = data.get('image') # Base64 data from frontend

        if not user_message and not image_data:
            return jsonify({"error": "No message or image provided"}), 400

        # --- IMAGE GENERATION DETECTION (Only if no input image is provided) ---
        if not image_data and (user_message.lower().startswith("generate") or "image" in user_message.lower()):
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
                    "response": "I tried to generate an image but it failed. Please check your OpenRouter credits or try again."
                })

        # --- TEXT / IMAGE UNDERSTANDING (OpenRouter - Free Models) ---
        selected_model = "google/gemma-3-27b-it:free" # Default high-quality free model
        
        # Combine system prompt with user message for models that don't support 'system' role
        full_user_message = f"{SYSTEM_PROMPT}\n\nUser Question: {user_message}"
        
        messages = []
        if image_data:
            selected_model = "nvidia/nemotron-nano-12b-v2-vl:free" # Vision-capable free model
            user_content = []
            if user_message:
                user_content.append({"type": "text", "text": full_user_message})
            user_content.append({
                "type": "image_url",
                "image_url": {"url": image_data}
            })
            messages.append({"role": "user", "content": user_content})
        else:
            messages.append({"role": "user", "content": full_user_message})

        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost:5000",
                "X-Title": "Aura AI Assistant"
            },
            json={
                "model": selected_model,
                "messages": messages,
                "max_tokens": 1000
            },
            timeout=60
        )
        
        if response.status_code != 200:
            return jsonify({"type": "text", "response": "API Error: " + response.text}), 500
            
        data = response.json()
        bot_response = data["choices"][0]["message"]["content"]
        return jsonify({"type": "text", "response": bot_response})

    except Exception as e:
        print(f"Chat Error: {e}")
        return jsonify({
            "type": "text", 
            "response": "I'm having a bit of trouble connecting to my brain. Please try again in a moment."
        })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
