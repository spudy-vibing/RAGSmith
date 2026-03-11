"""BM25 keyword search service for hybrid retrieval.

BM25 (Best Match 25) is a ranking function used by search engines
to rank documents based on term frequency and inverse document frequency.

Key concepts:
- TF (Term Frequency): How often a term appears in a document
- IDF (Inverse Document Frequency): How rare a term is across all documents
- Document length normalization: Longer documents don't get unfair advantage

BM25 formula:
score(D,Q) = Σ IDF(qi) * (f(qi,D) * (k1+1)) / (f(qi,D) + k1 * (1-b+b*|D|/avgdl))

Where:
- f(qi,D): frequency of query term qi in document D
- |D|: length of document D
- avgdl: average document length
- k1: term frequency saturation parameter (typically 1.2-2.0)
- b: document length normalization (typically 0.75)
"""

import re
from typing import Optional

from rank_bm25 import BM25Okapi


class BM25Index:
    """BM25 index for a collection of documents."""

    def __init__(
        self,
        k1: float = 1.5,
        b: float = 0.75,
        epsilon: float = 0.25,
    ):
        """
        Initialize BM25 index.

        Args:
            k1: Term frequency saturation parameter.
                Higher values give more weight to term frequency.
            b: Document length normalization factor.
                0 = no normalization, 1 = full normalization.
            epsilon: IDF smoothing parameter.
        """
        self.k1 = k1
        self.b = b
        self.epsilon = epsilon
        self.index: Optional[BM25Okapi] = None
        self.documents: list[dict] = []
        self.tokenized_corpus: list[list[str]] = []

    def tokenize(self, text: str) -> list[str]:
        """
        Tokenize text for BM25 indexing.

        Simple tokenization with lowercasing and alphanumeric filtering.
        For production, consider using spaCy or nltk.

        Args:
            text: Input text to tokenize

        Returns:
            List of tokens
        """
        # Lowercase
        text = text.lower()
        # Split on non-alphanumeric characters
        tokens = re.findall(r"\b[a-z0-9]+\b", text)
        # Remove very short tokens
        tokens = [t for t in tokens if len(t) > 1]
        return tokens

    def build_index(self, documents: list[dict]) -> None:
        """
        Build BM25 index from documents.

        Args:
            documents: List of documents, each with 'id' and 'text' keys
        """
        self.documents = documents
        self.tokenized_corpus = [
            self.tokenize(doc.get("text", "")) for doc in documents
        ]
        self.index = BM25Okapi(self.tokenized_corpus, k1=self.k1, b=self.b)

    def search(
        self, query: str, top_k: int = 10, min_score: float = 0.0
    ) -> list[dict]:
        """
        Search for documents matching the query.

        Args:
            query: Search query
            top_k: Maximum number of results to return
            min_score: Minimum BM25 score threshold

        Returns:
            List of results with document info and scores
        """
        if not self.index or not self.documents:
            return []

        tokenized_query = self.tokenize(query)
        if not tokenized_query:
            return []

        # Get BM25 scores for all documents
        scores = self.index.get_scores(tokenized_query)

        # Create scored results
        results = []
        for idx, score in enumerate(scores):
            if score > min_score:
                results.append(
                    {
                        "id": self.documents[idx].get("id"),
                        "text": self.documents[idx].get("text"),
                        "score": float(score),
                        "rank": 0,  # Will be set after sorting
                        "metadata": self.documents[idx].get("metadata", {}),
                    }
                )

        # Sort by score descending and assign ranks
        results.sort(key=lambda x: x["score"], reverse=True)
        for i, result in enumerate(results[:top_k]):
            result["rank"] = i + 1

        return results[:top_k]

    def get_document_count(self) -> int:
        """Return the number of indexed documents."""
        return len(self.documents)


class BM25Service:
    """Service for managing BM25 indices."""

    def __init__(self):
        """Initialize the BM25 service."""
        self.indices: dict[str, BM25Index] = {}

    def create_index(
        self,
        collection_name: str,
        documents: list[dict],
        k1: float = 1.5,
        b: float = 0.75,
    ) -> BM25Index:
        """
        Create and store a BM25 index for a collection.

        Args:
            collection_name: Name of the collection
            documents: List of documents to index
            k1: BM25 k1 parameter
            b: BM25 b parameter

        Returns:
            The created BM25Index
        """
        index = BM25Index(k1=k1, b=b)
        index.build_index(documents)
        self.indices[collection_name] = index
        return index

    def get_index(self, collection_name: str) -> Optional[BM25Index]:
        """
        Get an existing index by name.

        Args:
            collection_name: Name of the collection

        Returns:
            BM25Index if exists, None otherwise
        """
        return self.indices.get(collection_name)

    def search(
        self,
        collection_name: str,
        query: str,
        top_k: int = 10,
        min_score: float = 0.0,
    ) -> list[dict]:
        """
        Search in a collection.

        Args:
            collection_name: Name of the collection to search
            query: Search query
            top_k: Maximum number of results
            min_score: Minimum score threshold

        Returns:
            List of search results
        """
        index = self.get_index(collection_name)
        if not index:
            return []

        return index.search(query, top_k=top_k, min_score=min_score)

    def delete_index(self, collection_name: str) -> bool:
        """
        Delete an index.

        Args:
            collection_name: Name of the collection

        Returns:
            True if deleted, False if not found
        """
        if collection_name in self.indices:
            del self.indices[collection_name]
            return True
        return False

    def list_indices(self) -> list[str]:
        """Return list of all index names."""
        return list(self.indices.keys())


def reciprocal_rank_fusion(
    results_lists: list[list[dict]],
    k: int = 60,
    score_field: str = "score",
) -> list[dict]:
    """
    Combine multiple ranked lists using Reciprocal Rank Fusion.

    RRF is superior to linear score combination because:
    1. It's scale-invariant (doesn't matter if scores are 0-1 or 0-100)
    2. It's robust to outliers
    3. It works well even when score distributions differ

    Formula: RRF(d) = Σ 1/(k + rank(d)) for each ranking

    Args:
        results_lists: List of result lists, each list is a ranked list of results
        k: Rank constant (default 60, from original RRF paper)
        score_field: Field name containing the score

    Returns:
        Combined and re-ranked results
    """
    # Track RRF scores and best result info per document
    rrf_scores: dict[str, float] = {}
    doc_info: dict[str, dict] = {}

    for results in results_lists:
        for rank, result in enumerate(results, start=1):
            doc_id = result.get("id")
            if not doc_id:
                continue

            # RRF score contribution from this ranking
            rrf_contribution = 1.0 / (k + rank)
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + rrf_contribution

            # Keep the result with highest original score
            if doc_id not in doc_info or result.get(score_field, 0) > doc_info[
                doc_id
            ].get(score_field, 0):
                doc_info[doc_id] = result.copy()

    # Build final results with RRF scores
    final_results = []
    for doc_id, rrf_score in rrf_scores.items():
        result = doc_info[doc_id].copy()
        result["rrf_score"] = rrf_score
        result["original_score"] = result.get(score_field, 0)
        result["score"] = rrf_score  # Use RRF score as primary score
        final_results.append(result)

    # Sort by RRF score descending
    final_results.sort(key=lambda x: x["rrf_score"], reverse=True)

    # Assign final ranks
    for i, result in enumerate(final_results):
        result["rank"] = i + 1

    return final_results
