"""
Quick test: runs the actual RAGService.retrieve() with the REAL equipment_id from the DB
to confirm the fix works end-to-end.
"""
import asyncio
from dotenv import load_dotenv
load_dotenv()

# ---- paste your real equipment_id here (from MongoDB) ----
EQUIPMENT_ID = "69aa587b6bbe32bdd78cc57e"
TENANT_ID = "mvp_tenant"
# ----------------------------------------------------------

async def main():
    from app.services.database import connect_to_mongo
    from app.services.rag import RAGService

    print("Connecting to MongoDB...")
    await connect_to_mongo()

    rag = RAGService()

    queries = [
        "spark install java colab",
        "basics of Java",
        "equipment information",
    ]

    for q in queries:
        print(f"\nQuery: '{q}'")
        result = await rag.retrieve(
            query=q,
            k=5,
            equipment_id=EQUIPMENT_ID,
            tenant_id=TENANT_ID
        )
        print(f"  Chunks retrieved: {result.metadata.chunks_retrieved}")
        for i, chunk in enumerate(result.data):
            print(f"  [{i+1}] score={result.metadata.chunks[i].score:.4f} | {chunk.text[:100]!r}")


asyncio.run(main())
