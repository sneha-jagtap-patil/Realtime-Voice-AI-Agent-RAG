"""
Comprehensive System Diagnostic Script
Checks MongoDB connection and all AI service API keys (Gemini, Deepgram, Groq, ElevenLabs).

Run with:
  uv run python check_system.py
  or
  python check_system.py
"""
import os
import sys
import asyncio
from dotenv import load_dotenv
import httpx

# Ensure proper encoding on Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")
DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


async def main():
    print("=" * 65)
    print(" 🔍 SYSTEM HEALTH & API KEY DIAGNOSTIC CHECK")
    print("=" * 65)

    results = {}

    # 1. MongoDB Check
    print("\n1. Testing MongoDB Connection...")
    try:
        from motor.motor_asyncio import AsyncIOMotorClient
        import certifi

        client = AsyncIOMotorClient(
            MONGO_URL,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            tlsCAFile=certifi.where(),
            tlsAllowInvalidCertificates=True,
        )
        await client.admin.command('ping')
        print("   ✅ MongoDB: CONNECTED SUCCESSFUL")
        results["MongoDB"] = "OK"
    except ImportError:
        print("   ❌ MongoDB: FAILED - Missing 'motor' module.")
        print("      👉 Cause: You are running system python instead of the project virtual environment.")
        print("      👉 Solution: Run 'uv run python check_system.py' OR activate environment with '.\\.venv\\Scripts\\Activate.ps1'")
        results["MongoDB"] = "FAILED"
    except Exception as e:
        err_msg = str(e)
        if "NXDOMAIN" in err_msg or "not exist" in err_msg:
            print("   ❌ MongoDB: FAILED - Cluster hostname does not exist in DNS.")
            print("      👉 Cause: Your MongoDB Atlas free cluster has likely been deleted or paused due to 2-3 months of inactivity.")
            print("      👉 Action: Create a new cluster on https://cloud.mongodb.com and update MONGO_URL in backend/.env")
        else:
            print(f"   ❌ MongoDB: FAILED - {e}")
        results["MongoDB"] = "FAILED"

    # 2. Google Gemini Embeddings Check
    print("\n2. Testing Google Gemini API Key...")
    try:
        from google import genai

        genai_client = genai.Client(api_key=GOOGLE_API_KEY)
        res = genai_client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents="Test sentence"
        )
        dim = len(res.embeddings[0].values)
        print(f"   ✅ Gemini Embedding: WORKING (Model: {EMBEDDING_MODEL}, Vector Dim: {dim})")
        results["Gemini"] = "OK"
    except ImportError:
        print("   ❌ Gemini Embedding: FAILED - Missing 'google-genai' module in your active Python.")
        print("      👉 Cause: You ran 'python' in (base) environment. The dependencies are installed inside .venv.")
        print("      👉 Solution: Run 'uv run python check_system.py' OR activate environment with '.\\.venv\\Scripts\\Activate.ps1'")
        results["Gemini"] = "FAILED"
    except Exception as e:
        print(f"   ❌ Gemini Embedding: FAILED - {e}")
        results["Gemini"] = "FAILED"

    # 3. Deepgram STT Check
    print("\n3. Testing Deepgram API Key (Speech-to-Text)...")
    async with httpx.AsyncClient() as client:
        try:
            dg_resp = await client.get(
                "https://api.deepgram.com/v1/projects",
                headers={"Authorization": f"Token {DEEPGRAM_API_KEY}"}
            )
            if dg_resp.status_code in [200, 201]:
                print("   ✅ Deepgram STT: WORKING")
                results["Deepgram"] = "OK"
            else:
                print(f"   ❌ Deepgram STT: FAILED - Status {dg_resp.status_code}: {dg_resp.text}")
                results["Deepgram"] = "FAILED"
        except Exception as e:
            print(f"   ❌ Deepgram STT: FAILED - {e}")
            results["Deepgram"] = "FAILED"

        # 4. Groq LLM Check
        print("\n4. Testing Groq API Key (LLM)...")
        try:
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
                print(f"   ✅ Groq LLM: WORKING (Model: {GROQ_MODEL})")
                results["Groq"] = "OK"
            else:
                print(f"   ❌ Groq LLM: FAILED - Status {groq_resp.status_code}: {groq_resp.text}")
                results["Groq"] = "FAILED"
        except Exception as e:
            print(f"   ❌ Groq LLM: FAILED - {e}")
            results["Groq"] = "FAILED"

        # 5. ElevenLabs TTS Check
        print("\n5. Testing ElevenLabs API Key (Text-to-Speech)...")
        try:
            el_resp = await client.get(
                "https://api.elevenlabs.io/v1/models",
                headers={"xi-api-key": ELEVENLABS_API_KEY}
            )
            if el_resp.status_code == 200:
                print("   ✅ ElevenLabs TTS: WORKING")
                results["ElevenLabs"] = "OK"
            else:
                print(f"   ❌ ElevenLabs TTS: FAILED - Status {el_resp.status_code}: {el_resp.text}")
                print("      👉 Cause: The ElevenLabs API key is expired, invalid, or missing permissions.")
                print("      👉 Action: Obtain a new API key from https://elevenlabs.io and update ELEVENLABS_API_KEY in backend/.env")
                results["ElevenLabs"] = "FAILED"
        except Exception as e:
            print(f"   ❌ ElevenLabs TTS: FAILED - {e}")
            results["ElevenLabs"] = "FAILED"

    print("\n" + "=" * 65)
    print(" 📊 DIAGNOSTIC SUMMARY")
    print("=" * 65)
    for service, status in results.items():
        symbol = "✅" if status == "OK" else "❌"
        print(f"   {symbol} {service:15s}: {status}")
    print("=" * 65)


if __name__ == "__main__":
    asyncio.run(main())
