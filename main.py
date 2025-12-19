from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import os
from ocr import extract_ingredients_from_image  # Updated OCR module (now Gemini Vision)
from vector_search import search_toxic_ingredients, search_toxic_ingredients_for_query
from gemma_client import get_llm_response, get_chat_response  # Updated for Gemini text
from utils import clean_ingredient_list
import requests
from bs4 import BeautifulSoup

# Utility: Fetch snippet from external URL (optional for frontend info)
def fetch_url_snippet(url):
    try:
        resp = requests.get(url, timeout=5)
        soup = BeautifulSoup(resp.text, 'html.parser')
        p = soup.find('p')
        if p:
            text = p.get_text().strip()
            sentences = text.split('.')
            snippet = '.'.join(sentences[:3]).strip()
            if not snippet.endswith('.'):
                snippet += '.'
            return snippet
    except Exception:
        return None
    return None

load_dotenv()
app = Flask(__name__, static_folder="../frontend", static_url_path="")
CORS(app)

# ------------------------
# Static File Routes
# ------------------------
@app.route("/")
def serve_index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/style.css")
def serve_css():
    return send_from_directory(app.static_folder, "style.css")

@app.route("/script.js")
def serve_js():
    return send_from_directory(app.static_folder, "script.js")

# ------------------------
# Upload Image + Analyze
# ------------------------
@app.route('/upload-image', methods=['POST'])
def upload_image():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Check file type
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
        file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        if file_ext not in allowed_extensions:
            return jsonify({'error': 'Invalid file type. Please upload an image.'}), 400

        print("📷 Processing uploaded image:", file.filename)
        
        # STEP 1: Extract ingredients using Gemini Vision Model
        extracted_text = extract_ingredients_from_image(file)
        print("🔍 Gemini Vision Model - OCR extracted text:", extracted_text)
        
        # Handle OCR errors
        if extracted_text.startswith("Error"):
            return jsonify({'error': extracted_text}), 500

        # STEP 2: Clean and parse ingredients
        ingredients = clean_ingredient_list(extracted_text)
        print("✨ Parsed ingredients for database search:", ingredients)
        
        if not ingredients:
            return jsonify({
                'summary': 'No ingredients could be extracted from the image. Please ensure the image contains a clear ingredients list and try again.'
            })

        # STEP 3: Search Qdrant database for toxic ingredient matches
        matches = search_toxic_ingredients(ingredients)
        print(f"⚠️  Qdrant Database - Toxic matches found: {len(matches)}")
        if matches:
            print("Toxic ingredients detected:", [m.get('ingredient') for m in matches])
            print("Full toxic match details:")
            for m in matches:
                print(m)
        
        # STEP 4: Generate analysis using Gemini Text Model
        user_prompt = f"""
INGREDIENT ANALYSIS REQUEST:

- Total Ingredients Extracted from Label: {len(ingredients)}
- Total Ingredients Found in Database (with toxicity or processing info): {len(matches)}
- Ingredient List: {', '.join(ingredients)}

Please analyze this product's ingredient list and provide:

**TOXICITY & PROCESSING SUMMARY:**
- Total ingredients (from label): {len(ingredients)}
- Ingredients flagged as toxic or ultra-processed: {len(matches)}
- Breakdown by:
  • Harmful / Toxic (chemicals, carcinogens etc.)
  • Ultra-processed (NOVA group 4 foods)
  • Low/Uncertain / Safe

**DETAILED INGREDIENT ANALYSIS:**
For each concerning ingredient found, provide:
• [Ingredient Name]
  - Safety Status: [Safe/Concerning/Harmful/Ultra-processed]
  - Classification/Processing: [Regulatory classification or NOVA group if available]
  - Health Concerns: [AI-generated consumer-friendly explanation]
  - Authorities/Source: [Which regulatory body or NOVA classification]

**OVERALL PRODUCT ASSESSMENT:**
[Overall safety rating and consumer recommendation]

**KEY RECOMMENDATIONS:**
[Specific actionable advice for consumers]
"""


        # Get comprehensive analysis from Gemini
        ai_summary, _ = get_llm_response(matches, ingredients, user_prompt)
        print("🤖 Gemini analysis - Analysis completed")

        return jsonify({
            "summary": ai_summary,
            "ingredients_found": len(ingredients),
            "toxic_matches": len(matches)
        })

    except Exception as e:
        print(f"❌ Upload processing error: {str(e)}")
        return jsonify({'error': f'Error processing image: {str(e)}'}), 500

# ------------------------
# Chatbot Ask Endpoint
# ------------------------
@app.route('/ask', methods=['POST'])
def ask():
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        print("💬 User query:", query)
        
        if not query:
            return jsonify({"summary": "Please ask me a question about food ingredients or toxicology."})
        
        # Simple greetings without LLM
        greetings = {
            "hi": "Hello! I'm ToxiCheck, your ingredient safety assistant. Ask me about any food ingredient!",
            "hello": "Hello! I'm ToxiCheck. I can help you understand ingredient safety. What would you like to know?",
            "hey": "Hey there! I'm here to help with ingredient safety questions. What's on your mind?",
            "bye": "Goodbye! Stay informed about what you eat. Take care!",
            "goodbye": "Goodbye! Remember to always check your ingredient labels. Have a great day!",
            "thanks": "You're welcome! Feel free to ask more questions about ingredient safety.",
            "thank you": "You're very welcome! I'm here whenever you need ingredient safety information.",
            "good morning": "Good morning! Ready to help you make informed choices about ingredients today.",
            "good evening": "Good evening! How can I help you with ingredient safety tonight?",
            "good night": "Good night! Sweet dreams and remember to read those labels!"
        }
        
        if query.lower() in greetings:
            return jsonify({"summary": greetings.get(query.lower())})

        # STEP 4: Search database and generate response using Gemini
        matches = search_toxic_ingredients_for_query(query, top_n=5)
        print(f"🔍 Qdrant Database - Matches found: {len(matches)}")
        if matches:
            print("Full toxic match details:")
            for m in matches:
                print(m)

        # Generate chatbot response using Gemini
        summary, _ = get_chat_response(matches, [], query)  # if no OCR list here
        print("🤖 Gemini model - Chat response generated")
        
        return jsonify({
            "summary": summary,
            "database_matches": len(matches)
        })

    except Exception as e:
        print(f"❌ Chat processing error: {str(e)}")
        return jsonify({"summary": "Sorry, I encountered an error processing your question. Please try again."})

# ------------------------
# Health Check Endpoint
# ------------------------
@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "ToxiCheck Backend",
        "ocr_model": "gemini-2.5-flash (Vision OCR/Ingredient Extraction)",
        "vector_db": "Qdrant",
        "analysis_model": "gemini-2.5-flash (Text Analysis & Chat)"
    })

# ------------------------
# Error Handlers
# ------------------------
@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File too large. Please upload an image under 10MB.'}), 413

@app.errorhandler(500)
def internal_error(e):
    return jsonify({'error': 'Internal server error. Please try again.'}), 500

# ------------------------
# Run Flask
# ------------------------
if __name__ == '__main__':
    required_vars = ['GOOGLE_API_KEY1', 'QDRANT_URL', 'QDRANT_API_KEY']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"❌ Missing environment variables: {missing_vars}")
        print("Please check your .env file")
        exit(1)
    
    print("🚀 Starting ToxiCheck Backend...")
    print("📷 Vision Model: gemini-1.5-flash (OCR/Ingredient Extraction)")
    print("🔍 Vector Database: Qdrant (Toxic Ingredient Search)")
    print("🤖 Analysis Model: gemini-1.5-flash (Response Generation)")
    print("")
    print("WORKFLOW:")
    print("1. Image → Gemini Vision Model → Extract Ingredients")
    print("2. Ingredients → Qdrant Database → Find Toxic Matches") 
    print("3. Matches → Gemini Model → Generate Analysis")
    print("")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
