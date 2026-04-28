"""
Quick test to verify Google API key and embedding model access.
Run: uv run python test_api_key.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")

print(f"API Key: {GOOGLE_API_KEY[:12]}..." if GOOGLE_API_KEY else "❌ API Key NOT found")
print(f"Embedding Model: {EMBEDDING_MODEL}")

from google import genai

# Test 1: List ALL available models
print("\n=== Test 1: List available models ===")
try:
    client = genai.Client(api_key=GOOGLE_API_KEY)
    count = 0
    for m in client.models.list():
        count += 1
        if "embed" in m.name.lower():
            print(f"  📦 EMBED: {m.name}")
    if count == 0:
        print("  ❌ No models available at all — API key is likely expired/invalid!")
    else:
        print(f"  Total models found: {count}")
except Exception as e:
    print(f"  ❌ Failed: {e}")

# Test 2: Try the actual production model
print(f"\n=== Test 2: Embed with {EMBEDDING_MODEL} ===")
try:
    client = genai.Client(api_key=GOOGLE_API_KEY)
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents="Hello, this is a test."
    )
    print(f"  ✅ SUCCESS! Embedding dim: {len(response.embeddings[0].values)}")
except Exception as e:
    print(f"  ❌ FAILED: {e}")

# Test 3: Try gemini-embedding-001 (without models/ prefix)
print(f"\n=== Test 3: Embed with gemini-embedding-001 ===")
try:
    client = genai.Client(api_key=GOOGLE_API_KEY)
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents="Hello, this is a test."
    )
    print(f"  ✅ SUCCESS! Embedding dim: {len(response.embeddings[0].values)}")
except Exception as e:
    print(f"  ❌ FAILED: {e}")

# Test 4: Try text-embedding-004 
print(f"\n=== Test 4: Embed with text-embedding-004 ===")
try:
    client = genai.Client(api_key=GOOGLE_API_KEY)
    response = client.models.embed_content(
        model="models/text-embedding-004",
        contents="Hello, this is a test."
    )
    print(f"  ✅ SUCCESS! Embedding dim: {len(response.embeddings[0].values)}")
except Exception as e:
    print(f"  ❌ FAILED: {e}")
