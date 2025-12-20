import re
import json

def clean_ingredient_list(text):
    """
    Clean and parse ingredient text extracted from OCR/vision model.
    Returns a list of cleaned ingredient names.
    """
    if not text or text.strip() == "":
        return []
    
    try:
        # Try to parse as JSON first (if vision model returns JSON)
        if text.strip().startswith('[') or text.strip().startswith('{'):
            try:
                data = json.loads(text)
                if isinstance(data, list):
                    return [clean_single_ingredient(item) for item in data if item and str(item).strip()]
                elif isinstance(data, dict) and 'ingredients' in data:
                    return [clean_single_ingredient(item) for item in data['ingredients'] if item and str(item).strip()]
            except json.JSONDecodeError:
                pass
    
        # Handle plain text ingredient lists
        # Remove common prefixes
        text = re.sub(r'^.*?ingredients?:?\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'^.*?contains?:?\s*', '', text, flags=re.IGNORECASE)
        
        # Split by various delimiters
        items = re.split(r'[,;|\n•·‧◦▪▫]+', text)
        
        # Clean each ingredient
        cleaned_ingredients = []
        for item in items:
            cleaned = clean_single_ingredient(item)
            if cleaned and len(cleaned) > 1:  # Skip empty or single character items
                # Skip common non-ingredients
                skip_words = {
                    'and', 'or', 'the', 'a', 'an', 'in', 'on', 'at', 'by', 'for', 
                    'with', 'from', 'may', 'contain', 'contains', 'including',
                    'allergens', 'allergen', 'ingredients', 'ingredient'
                }
                if cleaned.lower() not in skip_words:
                    cleaned_ingredients.append(cleaned)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_ingredients = []
        for ingredient in cleaned_ingredients:
            ingredient_lower = ingredient.lower()
            if ingredient_lower not in seen:
                seen.add(ingredient_lower)
                unique_ingredients.append(ingredient)
        
        return unique_ingredients[:25]  # Limit to first 25 ingredients
        
    except Exception as e:
        print(f"❌ Error cleaning ingredients: {str(e)}")
        # Fallback: simple comma split
        items = text.split(',')
        return [item.strip().capitalize() for item in items if item.strip() and len(item.strip()) > 1]

def clean_single_ingredient(ingredient):
    """
    Clean a single ingredient string.
    """
    if not ingredient:
        return ""
    
    ingredient = str(ingredient).strip()
    
    # Remove parenthetical information (allergen warnings, etc.)
    ingredient = re.sub(r'\([^)]*\)', '', ingredient)
    
    # Remove percentage indicators
    ingredient = re.sub(r'\d+\.?\d*%', '', ingredient)
    
    # Remove weight/volume indicators  
    ingredient = re.sub(r'\d+\.?\d*\s*(g|mg|kg|oz|lb|ml|l|fl\s*oz)\b', '', ingredient, flags=re.IGNORECASE)
    
    # Remove quotation marks
    ingredient = re.sub(r'["""]', '', ingredient)
    
    # Remove leading/trailing punctuation and whitespace
    ingredient = re.sub(r'^[,;.\-\s]+|[,;.\-\s]+$', '', ingredient)
    
    # Normalize whitespace
    ingredient = re.sub(r'\s+', ' ', ingredient)
    
    # Capitalize appropriately
    if ingredient:
        # Handle special cases like "pH" or chemical names
        if not re.search(r'\d', ingredient) and len(ingredient.split()) == 1:
            ingredient = ingredient.capitalize()
        else:
            # For multi-word ingredients or those with numbers
            words = ingredient.split()
            capitalized_words = []
            for word in words:
                if word.lower() in ['and', 'or', 'of', 'in', 'on', 'at', 'by', 'for', 'with', 'from']:
                    capitalized_words.append(word.lower())
                else:
                    capitalized_words.append(word.capitalize())
            ingredient = ' '.join(capitalized_words)
    
    return ingredient

def normalize_ingredient_name(name):
    """
    Normalize ingredient names for better matching.
    """
    if not name:
        return ""
    
    # Convert to lowercase for comparison
    normalized = name.lower().strip()
    
    # Remove common suffixes/prefixes
    normalized = re.sub(r'\s*(natural|artificial|synthetic|organic)\s*', ' ', normalized)
    normalized = re.sub(r'\s*(flavor|flavoring|colour|coloring|color)\s*', ' ', normalized)
    normalized = re.sub(r'\s*(extract|powder|oil|acid|salt)\s*$', '', normalized)
    
    # Normalize whitespace
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    
    return normalized

def is_valid_ingredient(ingredient):
    """
    Check if a string looks like a valid food ingredient.
    """
    if not ingredient or len(ingredient) < 2:
        return False
    
    # Skip pure numbers
    if ingredient.isdigit():
        return False
    
    # Skip single characters (except valid ones like vitamins)
    if len(ingredient) == 1 and ingredient.upper() not in ['A', 'B', 'C', 'D', 'E', 'K']:
        return False
    
    # Skip common non-ingredient phrases
    non_ingredients = {
        'may contain', 'contains', 'allergens', 'nutrition facts',
        'serving size', 'calories', 'total fat', 'sodium', 'sugar',
        'protein', 'manufactured', 'distributed', 'best before'
    }
    
    ingredient_lower = ingredient.lower()
    for non_ingredient in non_ingredients:
        if non_ingredient in ingredient_lower:
            return False
    
    return True