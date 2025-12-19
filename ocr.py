import os
import json
import base64
import requests
from dotenv import load_dotenv
from PIL import Image
import io
import re

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY1")
DEFAULT_MODEL = "gemini-2.5-flash"
GOOGLE_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{DEFAULT_MODEL}:generateContent?key={GOOGLE_API_KEY}"


def extract_ingredients_from_image(file):
    """
    Extract ingredients from an image using Google Gemini Vision Model.
    Returns the raw ingredient text with minimal cleaning.
    The actual parsing happens in utils.py
    """
    try:
        # Convert image to base64
        if hasattr(file, "stream"):  # Flask FileStorage
            image = Image.open(file.stream).convert("RGB")
        else:
            image = Image.open(file).convert("RGB")

        # Resize image if too large
        max_size = (1024, 1024)
        image.thumbnail(max_size, Image.Resampling.LANCZOS)

        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_b64 = base64.b64encode(buffered.getvalue()).decode()

        # Gemini API request with improved prompt
        data = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                "Extract the complete INGREDIENTS list from this food product label.\n\n"
                                "CRITICAL RULES:\n"
                                "1. Extract ALL text from 'INGREDIENTS:' onwards\n"
                                "2. Include EVERYTHING: main ingredients, sub-ingredients in parentheses, "
                                "ingredients after phrases like 'CONTAINS LESS THAN', 'MAY CONTAIN', etc.\n"
                                "3. Preserve ALL commas, parentheses, and original formatting\n"
                                "4. Stop ONLY at clear section breaks like 'CONTAINS:', 'ALLERGEN INFO:', "
                                "'NUTRITION FACTS', 'STORAGE', 'BEST BEFORE'\n"
                                "5. Return ONLY the ingredients text, nothing else\n\n"
                                "Example output format:\n"
                                "Soybean Oil, Water, Salt, Contains Less Than 2% Of: Hydrogenated Soybean Oil, "
                                "Garlic (Dried), Lactic Acid (A Preservative), Natural Flavors, Soy Lecithin"
                            )
                        },
                        {
                            "inline_data": {
                                "mime_type": "image/png",
                                "data": img_b64
                            }
                        }
                    ]
                }
            ]
        }

        response = requests.post(GOOGLE_API_URL, json=data, timeout=45)

        if response.status_code == 200:
            result = response.json()
            extracted_text = result["candidates"][0]["content"]["parts"][0]["text"]
            print("📷 Gemini Vision Model - Raw OCR Output:")
            print(extracted_text)
            print("-" * 80)

            # Minimal cleaning - just remove obvious OCR artifacts
            cleaned_text = minimal_ocr_cleanup(extracted_text)
            print("✅ After minimal cleanup:")
            print(cleaned_text)
            print("-" * 80)

            return cleaned_text
        else:
            print(f"❌ OCR API Error: {response.status_code} - {response.text}")
            return "Error: Could not extract ingredients from image"

    except Exception as e:
        print(f"❌ OCR Processing Error: {str(e)}")
        return f"Error processing image: {str(e)}"


def minimal_ocr_cleanup(text):
    """
    Minimal cleanup of OCR output.
    Only remove obvious formatting issues, preserve ALL ingredient content.
    The actual parsing/splitting happens in utils.py
    """
    if not text:
        return ""
    
    try:
        # Normalize whitespace (multiple spaces/newlines to single space)
        text = re.sub(r'\s+', ' ', text).strip()
        
        # If Gemini returned JSON format, extract the text
        if text.startswith('[') or text.startswith('{'):
            try:
                data = json.loads(text)
                if isinstance(data, list):
                    # Join list items with commas
                    text = ', '.join([str(i).strip() for i in data if i])
                elif isinstance(data, dict) and 'ingredients' in data:
                    text = ', '.join([str(i).strip() for i in data['ingredients'] if i])
            except json.JSONDecodeError:
                pass  # Not valid JSON, keep as text
        
        # Remove "INGREDIENTS:" prefix if present (case insensitive)
        text = re.sub(r'^ingredients?:\s*', '', text, flags=re.IGNORECASE)
        
        # Stop at clear section boundaries (but be conservative)
        # Only stop at standalone section headers, not mid-sentence mentions
        stop_patterns = [
            r'\n\s*CONTAINS:\s*',  # Allergen section
            r'\n\s*ALLERGEN\s+INFO',  # Allergen section
            r'\n\s*NUTRITION\s+FACTS',  # Nutrition section
            r'\n\s*STORAGE\s*:',  # Storage instructions
            r'\n\s*BEST\s+BEFORE',  # Expiry info
            r'\n\s*DISTRIBUTED\s+BY',  # Company info
        ]
        
        for pattern in stop_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                text = text[:match.start()]
                break
        
        # Final cleanup
        text = text.strip()
        text = text.strip('.,;:')  # Remove trailing punctuation
        
        return text
        
    except Exception as e:
        print(f"⚠️ Cleanup error: {str(e)}")
        return text.strip()


# Alternative: If you want even less processing
def extract_ingredients_raw(file):
    """
    Ultra-minimal version: Just extract text after INGREDIENTS with almost no processing.
    Use this if you want maximum control in utils.py
    """
    try:
        if hasattr(file, "stream"):
            image = Image.open(file.stream).convert("RGB")
        else:
            image = Image.open(file).convert("RGB")

        max_size = (1024, 1024)
        image.thumbnail(max_size, Image.Resampling.LANCZOS)

        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_b64 = base64.b64encode(buffered.getvalue()).decode()

        data = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": "Extract all text after 'INGREDIENTS:' from this label. Return exactly as written."
                        },
                        {
                            "inline_data": {
                                "mime_type": "image/png",
                                "data": img_b64
                            }
                        }
                    ]
                }
            ]
        }

        response = requests.post(GOOGLE_API_URL, json=data, timeout=45)

        if response.status_code == 200:
            result = response.json()
            text = result["candidates"][0]["content"]["parts"][0]["text"]
            # Just remove "INGREDIENTS:" prefix and normalize whitespace
            text = re.sub(r'^ingredients?:\s*', '', text, flags=re.IGNORECASE)
            text = re.sub(r'\s+', ' ', text).strip()
            return text
        else:
            return "Error: Could not extract ingredients from image"

    except Exception as e:
        return f"Error processing image: {str(e)}"