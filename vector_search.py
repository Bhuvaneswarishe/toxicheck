import os
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

# ================================
# Qdrant Configuration
# ================================
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
COLLECTION_NAME = "toxicheck"

client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)

# Embedding model
model = SentenceTransformer("BAAI/bge-small-en")   # 384-dim, compact, semantic
SIMILARITY_THRESHOLD = 0.5   # tuned threshold

# ================================
# IARC Group Mapping
# ================================
IARC_GROUPS = {
    "1": "Carcinogenic to humans",
    "2A": "Probably carcinogenic to humans",
    "2B": "Possibly carcinogenic to humans",
    "3": "Not classifiable as to its carcinogenicity to humans",
    "4": "Probably not carcinogenic to humans"
}

def map_toxicity(tox_type: str) -> str:
    if not tox_type:
        return "Unknown"
    return IARC_GROUPS.get(str(tox_type).upper(), tox_type)

# ================================
# Hybrid Search Helper
# ================================
def hybrid_search(query, top_n=5):
    """
    Hybrid retrieval using semantic similarity + keyword matching
    across name, synonyms, labels, and product_name (for NOVA).
    Handles both chemical hazards (toxicheck) and NOVA Group 4 foods.
    """
    query = query.lower().strip()
    embedding = model.encode(query).tolist()

    keyword_filter = models.Filter(
        should=[
            models.FieldCondition(key="name", match=models.MatchValue(value=query)),
            models.FieldCondition(key="synonyms", match=models.MatchValue(value=query)),
            models.FieldCondition(key="labels", match=models.MatchValue(value=query)),
            models.FieldCondition(key="product_name", match=models.MatchValue(value=query)),  # NOVA
        ]
    )

    result = client.search(
        collection_name=COLLECTION_NAME,
        query_vector=embedding,
        query_filter=keyword_filter,
        limit=top_n
    )

    matches = []
    for r in result:
        if r.score >= SIMILARITY_THRESHOLD:
            payload = r.payload
            if payload.get("dataset") == "nova" and payload.get("nova_group") == 4:
                # NOVA entry (ultra-processed foods)
                matches.append({
                    "ingredient": payload.get("product_name"),
                    "processing_level": "Ultra-processed (NOVA group 4)",
                    "source": "NOVA classification",
                    "url": "",
                    "score": round(r.score, 3)
                })
            else:
                # Toxicheck entry (chemicals, carcinogens etc.)
                matches.append({
                    "ingredient": payload.get("name"),
                    "toxicity_type": map_toxicity(payload.get("toxicity_type", "")),
                    "classification": payload.get("classification", ""),
                    "source": payload.get("source"),
                    "url": payload.get("url"),
                    "score": round(r.score, 3)
                })
    return matches

# ================================
# API: Search from ingredient list
# ================================
def search_toxic_ingredients(ingredients, top_n=5):
    """
    For a list of ingredients, search Qdrant for toxic matches or NOVA group 4 matches.
    Returns *all* matches above threshold.
    """
    matches = []
    for ing in ingredients:
        result = hybrid_search(ing, top_n=top_n)
        if result:
            matches.extend(result)
    return matches

# ================================
# API: Search for free-text query
# ================================
def search_toxic_ingredients_for_query(query, top_n=5):
    """
    Free-text search (e.g. chatbot questions).
    Uses hybrid semantic + keyword retrieval.
    """
    return hybrid_search(query, top_n=top_n)

# ================================
# End of File
