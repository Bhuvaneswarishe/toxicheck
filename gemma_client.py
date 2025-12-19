import os
import requests
from dotenv import load_dotenv

load_dotenv()

# ================================
# Google Gemini API Config
# ================================
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY1")
DEFAULT_MODEL = "gemini-2.5-flash"
GOOGLE_API_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{DEFAULT_MODEL}:generateContent?key={GOOGLE_API_KEY}"
)


# ================================
# Build Context from Qdrant Matches
# ================================
def build_context(matches):
    """
    Convert Qdrant matches into a structured string for Gemini.
    Handles both toxic chemical matches and NOVA Group 4 foods.
    """
    context_str = ""
    for m in matches:
        ing = m.get("ingredient", "Unknown")
        if m.get("processing_level"):  # NOVA entry
            context_str += f"\nIngredient: {ing}\n"
            context_str += f" - Processing Level: {m['processing_level']}\n"
            context_str += f" - Authority: {m.get('source', 'NOVA system')}\n"
        else:  # Toxicheck entry
            risk = m.get("classification", "Unknown")
            authority = m.get("source", "Unknown")
            tox_type = m.get("toxicity_type", "")
            url = m.get("url", "")
            context_str += f"\nIngredient: {ing}\n"
            context_str += f" - Risk Level: {risk} ({tox_type})\n"
            context_str += f" - Authority: {authority}\n"
            if url:
                context_str += f" - URL: {url}\n"

    return context_str.strip()


# ================================
# Gemini Request Wrapper
# ================================
def _ask_gemini(prompt, model: str = DEFAULT_MODEL, timeout: int = 30):
    """
    Send prompt to Gemini API and return text response.
    """
    data = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}

    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GOOGLE_API_KEY}",
            json=data,
            timeout=timeout,
        )
        if response.status_code == 200:
            result = response.json()
            return result["candidates"][0]["content"]["parts"][0]["text"]
        else:
            return f"Error {response.status_code}: {response.text}"
    except Exception as e:
        return f"Gemini request failed: {str(e)}"


# ================================
# Main LLM Response
# ================================
def get_llm_response(matches, ingredients, user_query, model: str = DEFAULT_MODEL):
    """
    Use Gemini to enrich matched ingredients with side effects.
    Handles both toxic chemicals and NOVA group 4 foods.
    """
    if matches and len(matches) > 0:
        context = build_context(matches)

        prompt = f"""
You are a food safety expert.
Below are ingredients matched from toxicology and NOVA classification databases.
For each ingredient:
- If it has a Risk Level, explain side effects briefly.
- If it has a Processing Level (NOVA group 4), explain health concerns of ultra-processed foods.

Strict Output Format:
<Ingredient Name> → <Risk/Processing Level>
Authorities: <List of authorities exactly as given>
Side Effects: <Short plain language explanation>

Do not add unmatched ingredients.
Do not include counts or summaries.

Matched Ingredients:
{context}
"""
        reply = _ask_gemini(prompt, model=model, timeout=45)

        return (
            "Your product contains the following ingredients flagged by food safety authorities:\n\n"
            + reply,
            matches,
        )
    else:
        return "No harmful product found. Your ingredient is safe to use.", []


# ================================
# Chatbot Response (same rules)
# ================================
def get_chat_response(matches, ingredients, user_query, model: str = DEFAULT_MODEL):
    """
    Chatbot response: Handles both toxic chemicals and NOVA group 4 foods.
    """
    if matches and len(matches) > 0:
        context = build_context(matches)

        chat_prompt = f"""
Enrich the following matched ingredients with possible health concerns.
Rules:
- For toxic chemicals: include Risk Level, Authorities, Side Effects.
- For NOVA group 4: include Processing Level, Authorities, Health Concerns.

Strict Output Format:
<Ingredient Name> → <Risk/Processing Level>
Authorities: <Authorities exactly as given>
Side Effects: <Concise explanation in plain language>

Matched Ingredients:
{context}
"""
        reply = _ask_gemini(chat_prompt, model=model, timeout=30)

        return (
            "Your product contains the following ingredients flagged by food safety authorities:\n\n"
            + reply,
            matches,
        )
    else:
        return "No harmful product found. Your ingredient is safe to use.", []
