"""
Quick test script to check if embedding works correctly.
Run with: uv run python test_embed.py
"""
import os
from dotenv import load_dotenv
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
print(f"✅ API Key loaded: {GOOGLE_API_KEY[:10]}..." if GOOGLE_API_KEY else "❌ API Key NOT found in .env")

from google import genai

# Test with v1 API
print("\n--- Testing with api_version=v1 ---")
try:
    client = genai.Client(
        api_key=GOOGLE_API_KEY,
        http_options={"api_version": "v1"}
    )
    response = client.models.embed_content(
        model="text-embedding-004",
        contents="Hello, this is a test."
    )
    print(f"✅ SUCCESS! Embedding length: {len(response.embeddings[0].values)}")
    print(f"   First 5 values: {response.embeddings[0].values[:5]}")
except Exception as e:
    print(f"❌ FAILED with v1: {e}")

# Test with v1beta API (just for comparison)
print("\n--- Testing with api_version=v1beta ---")
try:
    client2 = genai.Client(
        api_key=GOOGLE_API_KEY,
        http_options={"api_version": "v1beta"}
    )
    response2 = client2.models.embed_content(
        model="text-embedding-004",
        contents="Hello, this is a test."
    )
    print(f"✅ SUCCESS with v1beta! Embedding length: {len(response2.embeddings[0].values)}")
except Exception as e:
    print(f"❌ FAILED with v1beta: {e}")

print("\n--- Listing available models ---")
try:
    client3 = genai.Client(api_key=GOOGLE_API_KEY, http_options={"api_version": "v1"})
    for m in client3.models.list():
        if "embed" in m.name.lower():
            print(f"   📦 {m.name}")
except Exception as e:
    print(f"❌ Could not list models: {e}")
