"""
Quick test to verify all 3 critical voice API keys
Run: uv run python test_voice_keys.py
"""
import os
import asyncio
from dotenv import load_dotenv
import httpx

load_dotenv()

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
GROQ_MODEL = "llama-3.3-70b-versatile" # "openai/gpt-oss-20b" doesn't exist on Groq!

async def check_keys():
    print("=== Testing API Keys ===")
    
    async with httpx.AsyncClient() as client:
        # 1. Deepgram Test
        print("\n1. Testing Deepgram...")
        dg_resp = await client.get(
            "https://api.deepgram.com/v1/projects",
            headers={"Authorization": f"Token {DEEPGRAM_API_KEY}"}
        )
        if dg_resp.status_code in [200, 201]:
            print("  ✅ Deepgram Key is WORKING")
        else:
            print(f"  ❌ Deepgram Failed: {dg_resp.status_code} - {dg_resp.text}")

        # 2. Groq Test
        print("\n2. Testing Groq...")
        groq_resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": "Hi"}],
                "max_tokens": 5
            }
        )
        if groq_resp.status_code == 200:
            print("  ✅ Groq Key is WORKING")
        else:
            print(f"  ❌ Groq Failed: {groq_resp.status_code} - {groq_resp.text}")

        # 3. ElevenLabs Test
        print("\n3. Testing ElevenLabs...")
        el_resp = await client.get(
            "https://api.elevenlabs.io/v1/models",
            headers={"xi-api-key": ELEVENLABS_API_KEY}
        )
        if el_resp.status_code == 200:
            print("  ✅ ElevenLabs Key is WORKING")
        else:
            print(f"  ❌ ElevenLabs Failed: {el_resp.status_code} - {el_resp.text}")

if __name__ == "__main__":
    asyncio.run(check_keys())
