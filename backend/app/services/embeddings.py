from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from google import genai
from app.services.config import settings


class EmbeddingService:
    def __init__(self):
        # Debug line - remove after fixing
        print("🔑 API KEY FOUND:", settings.GOOGLE_API_KEY[:10] if settings.GOOGLE_API_KEY else "❌ NONE - KEY IS MISSING!")
        
        # Gemini Client
        self.client = genai.Client(api_key=settings.GOOGLE_API_KEY)
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            is_separator_regex=False,
        )

    def split_text(self, text: str) -> List[str]:
        if not text or not text.strip():
            return []
        return self.text_splitter.split_text(text)

    def embed_text(self, text: str) -> List[float]:
        if not text or not text.strip():
            raise ValueError("Cannot embed empty text")
        try:
            response = self.client.models.embed_content(
                model=settings.EMBEDDING_MODEL,
                contents=text
            )
            if not response.embeddings:
                raise ValueError("No embeddings returned")
            embedding = response.embeddings[0].values
            return [float(x) for x in embedding]
        except Exception as e:
            print("🔥 EMBED ERROR:", e)
            raise