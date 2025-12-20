import pandas as pd
import time
import os
from openpyxl import load_workbook
from langdetect import detect, DetectorFactory

# Import your Toxicheck functions (adjust import if needed)
from vector_search import search_toxic_ingredients
from gemma_client import get_llm_response
DetectorFactory.seed = 0   # make langdetect consistent

# ================================
# Config
# ================================
INPUT_CSV = r"E:\vlinder\toxicheck\datas\japan_food_products.csv"   # adjust path
OUTPUT_XLSX = "testing.xlsx"

BATCH_SIZE = 10
WAIT_TIME = 30   # seconds


# ================================
# Helper: Append to Excel (fixed)
# ================================
def append_to_excel(df: pd.DataFrame, output_file: str):
    """Append dataframe to Excel (create if doesn't exist)."""
    if not os.path.exists(output_file):
        # File doesn't exist, create it
        df.to_excel(output_file, index=False)
    else:
        # File exists, append to it
        with pd.ExcelWriter(output_file, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
            # Load existing workbook to find the next row
            existing_df = pd.read_excel(output_file)
            start_row = len(existing_df) + 1  # +1 to account for header
            
            df.to_excel(writer, index=False, header=False, startrow=start_row)


# Alternative approach using openpyxl directly (more reliable)
def append_to_excel_v2(df: pd.DataFrame, output_file: str):
    """Append dataframe to Excel using openpyxl directly."""
    if not os.path.exists(output_file):
        # File doesn't exist, create it
        df.to_excel(output_file, index=False)
    else:
        # File exists, append to it
        book = load_workbook(output_file)
        sheet = book.active
        
        # Append each row
        for row in df.itertuples(index=False):
            sheet.append(row)
        
        book.save(output_file)


# ================================
# Main Process (updated to use v2)
# ================================
def process_csv():
    df = pd.read_csv(INPUT_CSV)

    results = []
    for i, row in df.iterrows():
        product_name = row.get("product_name", "")
        country = row.get("country", "")
        brand = row.get("brand", "")
        ingredients_text = row.get("ingredients_text", "")

        # --- Skip non-English ingredient lists ---
        try:
            if not ingredients_text or detect(ingredients_text) != "en":
                print(f"⏩ Skipping {product_name} (non-English ingredients)")
                continue
        except Exception:
            print(f"⚠️ Could not detect language for: {product_name}, skipping.")
            continue

        # Convert ingredient text → list
        ingredients = [x.strip() for x in ingredients_text.split(",") if x.strip()]

        # Run Toxicheck pipeline
        matches = search_toxic_ingredients(ingredients)
        test_result, _ = get_llm_response(matches, ingredients, user_query="check toxic")

        results.append({
            "product_name": product_name,
            "country": country,
            "brand": brand,
            "ingredients_text": ingredients_text,
            "test_result": test_result
        })

        # Save every batch of 10 and wait
        if (i + 1) % BATCH_SIZE == 0:
            batch_df = pd.DataFrame(results)
            append_to_excel_v2(batch_df, OUTPUT_XLSX)  # Using the more reliable version
            results = []
            print(f"✅ Processed {i+1} rows, sleeping {WAIT_TIME}s...")
            time.sleep(WAIT_TIME)

    # Save last batch
    if results:
        batch_df = pd.DataFrame(results)
        append_to_excel_v2(batch_df, OUTPUT_XLSX)  # Using the more reliable version
        print("✅ Final batch saved.")


# ================================
# Run
# ================================
if __name__ == "__main__":
    process_csv()