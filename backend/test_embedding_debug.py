"""
Final embedding test with gemini-embedding-001 + google-genai SDK
Run with: uv run python test_embedding_debug.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")

print("=" * 60)
print("EMBEDDING TEST — gemini-embedding-001 via google-genai SDK")
print("=" * 60)
print(f"API Key   : {GOOGLE_API_KEY[:15]}..." if GOOGLE_API_KEY else "❌ NOT FOUND")
print(f"Model     : {EMBEDDING_MODEL}")
print()

try:
    from google import genai

    client = genai.Client(api_key=GOOGLE_API_KEY)
    
    print("Testing embed_content...")
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents="Hello, this is a test sentence for embedding."
    )
    vector = response.embeddings[0].values
    print(f"✅ SUCCESS! Vector length : {len(vector)}")
    print(f"   First 5 values         : {list(vector[:5])}")
    print()
    print("✅ Your EmbeddingService is ready to go!")

except Exception as e:
    import traceback
    print(f"❌ FAILED: {e}")
    traceback.print_exc()

print("=" * 60)
#69aa587b6bbe32bdd78cc57e