#!/usr/bin/env python3
"""
Vector Embeddings Service for RF Digital Forensics
Generates embeddings for RF signals, audio, transcripts, and analysis results
"""
from __future__ import annotations

import os
import hashlib
import json
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path

import numpy as np
import openai
from openai import OpenAI

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating vector embeddings for semantic search"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "text-embedding-3-small",
        dimensions: int = 1536,
        cache_dir: Optional[Path] = None,
    ):
        """
        Initialize embedding service

        Args:
            api_key: OpenAI API key (or set OPENAI_API_KEY env var)
            model: Embedding model to use (text-embedding-3-small, text-embedding-3-large, ada-002)
            dimensions: Embedding vector dimensions
            cache_dir: Optional directory to cache embeddings
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            logger.warning("No OpenAI API key provided. Embeddings will not work.")

        self.client = OpenAI(api_key=self.api_key) if self.api_key else None
        self.model = model
        self.dimensions = dimensions
        self.cache_dir = cache_dir

        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"EmbeddingService initialized: model={model}, dimensions={dimensions}")

    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text"""
        return hashlib.sha256(f"{self.model}:{text}".encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[List[float]]:
        """Load embedding from cache"""
        if not self.cache_dir:
            return None

        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, "r") as f:
                    data = json.load(f)
                    return data["embedding"]
            except Exception as e:
                logger.warning(f"Failed to load from cache: {e}")

        return None

    def _save_to_cache(self, cache_key: str, embedding: List[float]) -> None:
        """Save embedding to cache"""
        if not self.cache_dir:
            return

        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, "w") as f:
                json.dump({"embedding": embedding, "model": self.model}, f)
        except Exception as e:
            logger.warning(f"Failed to save to cache: {e}")

    def embed_text(self, text: str, use_cache: bool = True) -> Optional[List[float]]:
        """
        Generate embedding for text

        Args:
            text: Text to embed
            use_cache: Whether to use cache

        Returns:
            Embedding vector or None if failed
        """
        if not text or not text.strip():
            return None

        if not self.client:
            logger.error("OpenAI client not initialized. Cannot generate embeddings.")
            return None

        # Check cache
        cache_key = self._get_cache_key(text)
        if use_cache:
            cached = self._load_from_cache(cache_key)
            if cached:
                logger.debug(f"Loaded embedding from cache: {cache_key[:16]}...")
                return cached

        try:
            # Generate embedding
            response = self.client.embeddings.create(
                model=self.model,
                input=text,
                dimensions=self.dimensions if "text-embedding-3" in self.model else None,
            )

            embedding = response.data[0].embedding

            # Save to cache
            if use_cache:
                self._save_to_cache(cache_key, embedding)

            logger.debug(f"Generated embedding: {len(embedding)} dimensions")
            return embedding

        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            return None

    def embed_rf_signal_metadata(self, metadata: Dict[str, Any]) -> Optional[List[float]]:
        """
        Generate embedding for RF signal metadata

        Args:
            metadata: Dictionary containing RF signal metadata

        Returns:
            Embedding vector or None if failed
        """
        # Create descriptive text from metadata
        parts = []

        if freq := metadata.get("center_frequency_hz"):
            freq_mhz = freq / 1_000_000
            parts.append(f"Frequency: {freq_mhz:.3f} MHz")

        if bw := metadata.get("bandwidth_hz"):
            bw_khz = bw / 1_000
            parts.append(f"Bandwidth: {bw_khz:.1f} kHz")

        if mod := metadata.get("modulation_type"):
            parts.append(f"Modulation: {mod}")

        if power := metadata.get("power_dbfs"):
            parts.append(f"Power: {power} dBFS")

        if snr := metadata.get("snr_db"):
            parts.append(f"SNR: {snr} dB")

        if loc_name := metadata.get("location_name"):
            parts.append(f"Location: {loc_name}")

        if tags := metadata.get("tags"):
            parts.append(f"Tags: {', '.join(tags)}")

        if notes := metadata.get("notes"):
            parts.append(f"Notes: {notes}")

        text = " | ".join(parts)
        return self.embed_text(text)

    def embed_audio_metadata(self, metadata: Dict[str, Any]) -> Optional[List[float]]:
        """
        Generate embedding for audio recording metadata

        Args:
            metadata: Dictionary containing audio metadata

        Returns:
            Embedding vector or None if failed
        """
        parts = []

        if freq := metadata.get("frequency_hz"):
            freq_mhz = freq / 1_000_000
            parts.append(f"Frequency: {freq_mhz:.3f} MHz")

        if duration := metadata.get("duration_seconds"):
            parts.append(f"Duration: {duration:.1f}s")

        if content_type := metadata.get("content_type"):
            parts.append(f"Content: {content_type}")

        if lang := metadata.get("language_detected"):
            parts.append(f"Language: {lang}")

        if emergency := metadata.get("emergency_keywords"):
            parts.append(f"Emergency keywords: {', '.join(emergency)}")

        if transcript := metadata.get("transcript"):
            parts.append(f"Transcript: {transcript}")

        if loc_name := metadata.get("location_name"):
            parts.append(f"Location: {loc_name}")

        if tags := metadata.get("tags"):
            parts.append(f"Tags: {', '.join(tags)}")

        text = " | ".join(parts)
        return self.embed_text(text)

    def embed_analysis_result(self, result: Dict[str, Any]) -> Optional[List[float]]:
        """
        Generate embedding for analysis result

        Args:
            result: Dictionary containing analysis result data

        Returns:
            Embedding vector or None if failed
        """
        parts = []

        if analysis_type := result.get("analysis_type"):
            parts.append(f"Analysis: {analysis_type}")

        if classification := result.get("classification"):
            parts.append(f"Classification: {classification}")

        if threat := result.get("threat_level"):
            parts.append(f"Threat: {threat}")

        if confidence := result.get("confidence"):
            parts.append(f"Confidence: {confidence}")

        if findings := result.get("findings"):
            # Convert findings dict to text
            findings_text = json.dumps(findings) if isinstance(findings, dict) else str(findings)
            parts.append(f"Findings: {findings_text}")

        if recommendations := result.get("recommendations"):
            parts.append(f"Recommendations: {', '.join(recommendations)}")

        text = " | ".join(parts)
        return self.embed_text(text)

    def compute_similarity(
        self, embedding1: List[float], embedding2: List[float]
    ) -> float:
        """
        Compute cosine similarity between two embeddings

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Cosine similarity (0 to 1, higher is more similar)
        """
        if not embedding1 or not embedding2:
            return 0.0

        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)

        # Cosine similarity
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(dot_product / (norm1 * norm2))

    def batch_embed_texts(
        self, texts: List[str], use_cache: bool = True
    ) -> List[Optional[List[float]]]:
        """
        Generate embeddings for multiple texts (batch processing)

        Args:
            texts: List of texts to embed
            use_cache: Whether to use cache

        Returns:
            List of embedding vectors (None for failed embeddings)
        """
        if not self.client:
            logger.error("OpenAI client not initialized. Cannot generate embeddings.")
            return [None] * len(texts)

        embeddings = []

        # Check cache first
        uncached_indices = []
        uncached_texts = []

        for i, text in enumerate(texts):
            if not text or not text.strip():
                embeddings.append(None)
                continue

            cache_key = self._get_cache_key(text)
            if use_cache:
                cached = self._load_from_cache(cache_key)
                if cached:
                    embeddings.append(cached)
                    continue

            uncached_indices.append(i)
            uncached_texts.append(text)
            embeddings.append(None)  # Placeholder

        # Batch process uncached texts
        if uncached_texts:
            try:
                response = self.client.embeddings.create(
                    model=self.model,
                    input=uncached_texts,
                    dimensions=self.dimensions if "text-embedding-3" in self.model else None,
                )

                for i, data in enumerate(response.data):
                    original_idx = uncached_indices[i]
                    embedding = data.embedding
                    embeddings[original_idx] = embedding

                    # Cache it
                    if use_cache:
                        cache_key = self._get_cache_key(uncached_texts[i])
                        self._save_to_cache(cache_key, embedding)

                logger.info(f"Generated {len(uncached_texts)} embeddings in batch")

            except Exception as e:
                logger.error(f"Batch embedding failed: {e}")

        return embeddings


# Singleton instance
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service(
    cache_dir: Optional[Path] = None,
) -> EmbeddingService:
    """Get or create the global embedding service instance"""
    global _embedding_service

    if _embedding_service is None:
        if cache_dir is None:
            cache_dir = Path.home() / ".rf-forensics" / "embedding-cache"

        _embedding_service = EmbeddingService(cache_dir=cache_dir)

    return _embedding_service
