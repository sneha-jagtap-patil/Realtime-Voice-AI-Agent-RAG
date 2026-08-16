import asyncio
from typing import Any, Optional
from bson import ObjectId
from loguru import logger
from pydantic import BaseModel, Field

from app.services.database import get_database
from app.services.embeddings import EmbeddingService
from app.services.config import settings
from app.models.rag import ChunkContent, ChunkMetadata, RetrievalMetadata, RetrievalResult



embeddings_service = EmbeddingService()

EQUIPMENT_KEYWORDS = {
    "equipment", "machine", "maintenance", "schedule", "repair", "troubleshoot",
    "fault", "alarm", "startup", "shutdown", "temperature", "overheat",
    "inspection", "safety", "operation", "checklist", "part", "spare", "warn",
    "error", "reset", "cooling", "motor", "voltage", "pressure", "vibration"
}

NON_EQUIPMENT_KEYWORDS = {
    "java", "python", "programming", "weather", "story", "recruitment",
    "job", "interview", "music", "movie", "travel", "game", "math", "science"
}


def is_equipment_related_query(query: str) -> bool:
    text = (query or "").lower()
    if not text.strip():
        return False

    if any(word in text for word in NON_EQUIPMENT_KEYWORDS):
        return False

    return any(word in text for word in EQUIPMENT_KEYWORDS) or "equipment" in text or "machine" in text


class RAGService:
    def __init__(self, index_name: str = None):
        self.index_name = index_name or settings.VECTOR_INDEX_NAME
        logger.debug("RAGService initialized", index_name=self.index_name)

    async def retrieve(
        self,
        query: str,
        k: int = 5,
        equipment_id: str | None = None,
        tenant_id: str | None = None,
        extra_filters: dict[str, Any] | None = None,
    ) -> RetrievalResult:
        db = get_database()
        collection = db[settings.DOCUMENT_CHUNKS_COLLECTION]

        try:
            logger.info(f"Starting retrieval for query: '{query[:50]}...' (k={k})")

            if not is_equipment_related_query(query):
                logger.info(f"Query is not equipment-related, returning empty retrieval: '{query}'")
                return RetrievalResult(
                    data=[],
                    metadata=RetrievalMetadata(
                        query=query,
                        k=k,
                        chunks_retrieved=0,
                        equipment_id=equipment_id,
                        tenant_id=tenant_id,
                        chunks=[],
                    ),
                )

            if collection is None:
                raise ConnectionError("MongoDB collection is not initialized. Database connection failed.")
            
            try:
                logger.debug("Generating query embedding...")
                query_embedding = embeddings_service.embed_text(query)
                logger.debug("Query embedding generated successfully")
            except Exception as e:
                logger.error(f"Failed to generate query embedding: {e}")
                raise

            # --- Vector search filters ---
            # IMPORTANT: Only fields declared as "filter" type in the Atlas
            # vector index definition can go inside $vectorSearch "filter".
            # Fields NOT in the index (e.g. is_disabled) must be applied as a
            # separate $match stage AFTER the vector search.

            vector_filters = {}

            if equipment_id:
                try:
                    vector_filters["equipment_id"] = ObjectId(equipment_id)
                    logger.debug(f"Added equipment_id filter: {equipment_id}")
                except Exception as e:
                    logger.warning(f"Invalid equipment_id '{equipment_id}'; skipping filter. Error: {e}")

            if tenant_id:
                vector_filters["tenant_id"] = tenant_id
                logger.debug(f"Added tenant_id filter: {tenant_id}")

            if extra_filters:
                vector_filters.update(extra_filters)
                logger.debug(f"Added extra filters: {extra_filters}")

            vector_query = {
                "$vectorSearch": {
                    "index": self.index_name,
                    "path": "embedding",
                    "queryVector": query_embedding,
                    "numCandidates": k * 10,
                    "limit": k * 2,  # fetch extra so $match doesn't reduce below k
                }
            }

            if vector_filters:
                vector_query["$vectorSearch"]["filter"] = vector_filters

            pipeline = [
                vector_query,
                # Apply is_disabled as a $match AFTER vector search
                # (it cannot go inside $vectorSearch unless mapped in the Atlas index)
                {
                    "$match": {
                        "is_disabled": {"$ne": True}
                    }
                },
                {
                    "$limit": k
                },
                {
                    "$project": {
                        "_id": 1,
                        "chunk_id": 1,
                        "document_id": 1,
                        "file_name": 1,
                        "text": 1,
                        "chunk_index": 1,
                        "equipment_id": 1,
                        "tenant_id": 1,
                        "score": {"$meta": "vectorSearchScore"},
                    }
                }
            ]

            try:
                logger.debug(f"Executing vector search with index: {self.index_name}")
                cursor = collection.aggregate(pipeline)
                results = await cursor.to_list(length=k)
                logger.info(f"Retrieved {len(results)} results from vector search")
            except Exception as e:
                logger.error(f"Failed to execute vector search aggregation: {e}")
                raise

            chunk_data = []
            chunk_metadata = []

            try:
                for res in results:
                    text = (res.get("text") or "").strip()
                    if not text:
                        continue

                    chunk_data.append(ChunkContent(
                        text=text,
                        file_name=res.get("file_name"),
                        score=res.get("score"),
                    ))

                    chunk_metadata.append(ChunkMetadata(
                        chunk_id=res.get("chunk_id", ""),
                        document_id=str(res.get("document_id", "")),
                        equipment_id=str(res.get("equipment_id", "")),
                        tenant_id=res.get("tenant_id"),
                        chunk_index=res.get("chunk_index", 0),
                        score=res.get("score", 0.0),
                        file_name=res.get("file_name", ""),
                    ))

                logger.info(f"Successfully processed {len(chunk_data)} chunks")

            except Exception as e:
                logger.error(f"Failed to process search results: {e}")
                raise

            result = RetrievalResult(
                data=chunk_data,
                metadata=RetrievalMetadata(
                    query=query,
                    k=k,
                    chunks_retrieved=len(chunk_data),
                    equipment_id=equipment_id,
                    tenant_id=tenant_id,
                    chunks=chunk_metadata,
                ),
            )

            return result
        
        except Exception as e:
            logger.error(f"Error during retrieval operation: {e}")
            raise



            