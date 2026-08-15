"""
RAG Debug Script — Run this to isolate where retrieval is failing.

Usage:
  .\.venv\Scripts\Activate.ps1
  python test_rag_debug.py

Replace EQUIPMENT_ID below with a real ObjectId from your MongoDB 'document_chunks' collection.
"""
import asyncio
import sys

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from dotenv import load_dotenv
load_dotenv()

EQUIPMENT_ID = "PASTE_REAL_EQUIPMENT_ID_HERE"  # <- replace this
TENANT_ID = "mvp_tenant"
TEST_QUERY = "equipment"


async def main():
    from app.services.database import connect_to_mongo, get_database
    from app.services.rag import RAGService
    from app.services.embeddings import EmbeddingService

    print("=" * 60)
    print(" RAG PIPELINE DEBUG")
    print("=" * 60)

    # Step 1: DB connection
    print("\n[1] Connecting to MongoDB...")
    await connect_to_mongo()
    db = get_database()
    print("    OK Connected")

    # Step 2: Count raw documents in collection
    print("\n[2] Checking 'document_chunks' collection...")
    total = await db["document_chunks"].count_documents({})
    active = await db["document_chunks"].count_documents({"is_disabled": {"$ne": True}})
    tenant = await db["document_chunks"].count_documents({"tenant_id": TENANT_ID})
    print(f"    Total chunks               : {total}")
    print(f"    Active (not disabled)      : {active}")
    print(f"    With tenant_id '{TENANT_ID}': {tenant}")

    if total == 0:
        print("\n    No documents found! Upload documents first via the /equipment/{id}/documents API.")
        return

    # Show a sample doc's keys
    sample = await db["document_chunks"].find_one({})
    if sample:
        print(f"\n    Sample chunk keys  : {list(sample.keys())}")
        print(f"    equipment_id type  : {type(sample.get('equipment_id'))}")
        print(f"    embedding length   : {len(sample.get('embedding', []))}")

    # Step 3: Embedding test
    print("\n[3] Testing embedding generation...")
    try:
        emb_svc = EmbeddingService()
        vec = emb_svc.embed_text(TEST_QUERY)
        print(f"    OK Embedding — vector dim: {len(vec)}")
    except Exception as e:
        print(f"    FAILED: {e}")
        return

    rag = RAGService()

    # Step 4: Search with NO filters
    print("\n[4] Vector search NO filters...")
    try:
        r = await rag.retrieve(query=TEST_QUERY, k=5, equipment_id=None, tenant_id=None)
        print(f"    Chunks found: {r.metadata.chunks_retrieved}")
        if r.data:
            print(f"    First result: {r.data[0].text[:150]!r}")
        else:
            print("    0 results - Check Atlas vector index name and that 'embedding' field exists")
    except Exception as e:
        print(f"    ERROR: {e}")

    # Step 5: Search with tenant_id filter only
    print(f"\n[5] Vector search tenant_id='{TENANT_ID}' only...")
    try:
        r2 = await rag.retrieve(query=TEST_QUERY, k=5, equipment_id=None, tenant_id=TENANT_ID)
        print(f"    Chunks found: {r2.metadata.chunks_retrieved}")
        if r2.metadata.chunks_retrieved == 0:
            print("    0 results - 'tenant_id' may not be a filterable field in your Atlas index")
    except Exception as e:
        print(f"    ERROR: {e}")

    # Step 6: Search with equipment_id filter
    if EQUIPMENT_ID != "PASTE_REAL_EQUIPMENT_ID_HERE":
        print(f"\n[6] Vector search equipment_id='{EQUIPMENT_ID}' + tenant_id...")
        try:
            r3 = await rag.retrieve(query=TEST_QUERY, k=5, equipment_id=EQUIPMENT_ID, tenant_id=TENANT_ID)
            print(f"    Chunks found: {r3.metadata.chunks_retrieved}")
            if r3.metadata.chunks_retrieved == 0:
                print("    0 results - Either 'equipment_id' is not a filterable field in Atlas,")
                print("    or the equipment_id does not match what is stored in 'document_chunks'.")
            else:
                for i, chunk in enumerate(r3.data):
                    print(f"    Chunk {i+1}: score={r3.metadata.chunks[i].score:.4f} | {chunk.text[:100]!r}")
        except Exception as e:
            print(f"    ERROR: {e}")
    else:
        print("\n[6] Skipped - replace EQUIPMENT_ID at the top of this file with a real ObjectId")

    print("\n" + "=" * 60)
    print(" DONE")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
