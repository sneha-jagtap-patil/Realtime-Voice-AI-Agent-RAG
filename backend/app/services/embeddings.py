from typing import List
import google.genai as genai
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.services.config import settings


class EmbeddingService:

    def __init__(self):
        # Use google-genai (new SDK) with gemini-embedding-001
        # This is the only embedding model available via this API key
        self.client = genai.Client(api_key=settings.GOOGLE_API_KEY)
        self.model = settings.EMBEDDING_MODEL  # "models/gemini-embedding-001"

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            is_separator_regex=False,
        )

    def split_text(self, text: str) -> List[str]:
        if not text or not text.strip():
            return []
        chunks = self.text_splitter.split_text(text)
        return chunks

    def embed_text(self, text: str) -> List[float]:
        """Embed a single text string using google-genai SDK."""
        if not text or not text.strip():
            raise ValueError("Cannot embed empty text")

        response = self.client.models.embed_content(
            model=self.model,
            contents=text
        )
        return list(response.embeddings[0].values)

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of texts using google-genai SDK."""
        if not texts:
            return []

        valid_texts = [t for t in texts if t and t.strip()]
        if not valid_texts:
            return []

        embeddings = []
        for text in valid_texts:
            response = self.client.models.embed_content(
                model=self.model,
                contents=text
            )
            embeddings.append(list(response.embeddings[0].values))

        return embeddings
