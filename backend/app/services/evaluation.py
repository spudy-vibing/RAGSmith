"""Evaluation metrics service for RAG strategies.

Implements retrieval and generation quality metrics:
- Retrieval: Precision@K, Recall@K, MRR, NDCG
- Generation: Faithfulness (LLM-as-judge), Answer Relevancy
- Performance: Latency, token usage, cost
"""

import math
from typing import Optional

from app.services.llm import LLMService


class EvaluationService:
    """Service for computing RAG evaluation metrics."""

    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm_service = llm_service

    # ==================== Retrieval Metrics ====================

    def precision_at_k(
        self, retrieved_ids: list[str], relevant_ids: list[str], k: int
    ) -> float:
        """
        Precision@K: What fraction of the top-K retrieved docs are relevant?

        Formula: |relevant ∩ retrieved@K| / K

        Args:
            retrieved_ids: List of retrieved document IDs (ordered by rank)
            relevant_ids: List of ground truth relevant document IDs
            k: Number of top results to consider

        Returns:
            Precision score between 0 and 1
        """
        if k <= 0:
            return 0.0

        retrieved_at_k = set(retrieved_ids[:k])
        relevant_set = set(relevant_ids)
        hits = len(retrieved_at_k & relevant_set)

        return hits / k

    def recall_at_k(
        self, retrieved_ids: list[str], relevant_ids: list[str], k: int
    ) -> float:
        """
        Recall@K: What fraction of relevant docs are in top-K retrieved?

        Formula: |relevant ∩ retrieved@K| / |relevant|

        Args:
            retrieved_ids: List of retrieved document IDs (ordered by rank)
            relevant_ids: List of ground truth relevant document IDs
            k: Number of top results to consider

        Returns:
            Recall score between 0 and 1
        """
        if not relevant_ids:
            return 0.0

        retrieved_at_k = set(retrieved_ids[:k])
        relevant_set = set(relevant_ids)
        hits = len(retrieved_at_k & relevant_set)

        return hits / len(relevant_set)

    def mrr(self, retrieved_ids: list[str], relevant_ids: list[str]) -> float:
        """
        Mean Reciprocal Rank: 1/rank of the first relevant result.

        MRR rewards finding a relevant document early.

        Formula: 1 / rank_of_first_relevant

        Args:
            retrieved_ids: List of retrieved document IDs (ordered by rank)
            relevant_ids: List of ground truth relevant document IDs

        Returns:
            MRR score between 0 and 1
        """
        relevant_set = set(relevant_ids)

        for rank, doc_id in enumerate(retrieved_ids, start=1):
            if doc_id in relevant_set:
                return 1.0 / rank

        return 0.0

    def ndcg_at_k(
        self,
        retrieved_ids: list[str],
        relevant_ids: list[str],
        k: int,
        relevance_scores: Optional[dict[str, float]] = None,
    ) -> float:
        """
        Normalized Discounted Cumulative Gain at K.

        NDCG considers both relevance and position, with diminishing
        returns for documents ranked lower.

        Formula:
            DCG@K = Σ (2^rel_i - 1) / log2(i + 1)  for i in 1..K
            NDCG@K = DCG@K / IDCG@K

        Args:
            retrieved_ids: List of retrieved document IDs (ordered by rank)
            relevant_ids: List of ground truth relevant document IDs
            k: Number of top results to consider
            relevance_scores: Optional dict of doc_id -> relevance score (default: binary)

        Returns:
            NDCG score between 0 and 1
        """
        if k <= 0 or not relevant_ids:
            return 0.0

        # Build relevance mapping (binary if not provided)
        if relevance_scores is None:
            relevance_scores = {doc_id: 1.0 for doc_id in relevant_ids}

        def dcg(doc_ids: list[str], limit: int) -> float:
            """Compute DCG for a list of document IDs."""
            score = 0.0
            for i, doc_id in enumerate(doc_ids[:limit]):
                rel = relevance_scores.get(doc_id, 0.0)
                # Using (2^rel - 1) / log2(i + 2) formula
                score += (2**rel - 1) / math.log2(i + 2)
            return score

        # Actual DCG
        actual_dcg = dcg(retrieved_ids, k)

        # Ideal DCG (perfect ranking)
        ideal_ranking = sorted(
            relevant_ids, key=lambda x: relevance_scores.get(x, 0.0), reverse=True
        )
        ideal_dcg = dcg(ideal_ranking, k)

        if ideal_dcg == 0:
            return 0.0

        return actual_dcg / ideal_dcg

    def f1_at_k(
        self, retrieved_ids: list[str], relevant_ids: list[str], k: int
    ) -> float:
        """
        F1@K: Harmonic mean of Precision@K and Recall@K.

        Args:
            retrieved_ids: List of retrieved document IDs (ordered by rank)
            relevant_ids: List of ground truth relevant document IDs
            k: Number of top results to consider

        Returns:
            F1 score between 0 and 1
        """
        p = self.precision_at_k(retrieved_ids, relevant_ids, k)
        r = self.recall_at_k(retrieved_ids, relevant_ids, k)

        if p + r == 0:
            return 0.0

        return 2 * (p * r) / (p + r)

    def hit_rate_at_k(
        self, retrieved_ids: list[str], relevant_ids: list[str], k: int
    ) -> float:
        """
        Hit Rate@K: Whether at least one relevant doc is in top-K.

        Args:
            retrieved_ids: List of retrieved document IDs (ordered by rank)
            relevant_ids: List of ground truth relevant document IDs
            k: Number of top results to consider

        Returns:
            1.0 if at least one hit, 0.0 otherwise
        """
        retrieved_at_k = set(retrieved_ids[:k])
        relevant_set = set(relevant_ids)

        return 1.0 if (retrieved_at_k & relevant_set) else 0.0

    def compute_retrieval_metrics(
        self,
        retrieved_ids: list[str],
        relevant_ids: list[str],
        k_values: list[int] = [1, 3, 5, 10],
    ) -> dict:
        """
        Compute all retrieval metrics at various K values.

        Args:
            retrieved_ids: List of retrieved document IDs (ordered by rank)
            relevant_ids: List of ground truth relevant document IDs
            k_values: List of K values to compute metrics at

        Returns:
            Dictionary with all metrics
        """
        metrics = {
            "mrr": self.mrr(retrieved_ids, relevant_ids),
        }

        for k in k_values:
            metrics[f"precision@{k}"] = self.precision_at_k(
                retrieved_ids, relevant_ids, k
            )
            metrics[f"recall@{k}"] = self.recall_at_k(retrieved_ids, relevant_ids, k)
            metrics[f"ndcg@{k}"] = self.ndcg_at_k(retrieved_ids, relevant_ids, k)
            metrics[f"f1@{k}"] = self.f1_at_k(retrieved_ids, relevant_ids, k)
            metrics[f"hit_rate@{k}"] = self.hit_rate_at_k(retrieved_ids, relevant_ids, k)

        return metrics

    # ==================== Generation Metrics ====================

    async def faithfulness(
        self,
        answer: str,
        context_chunks: list[str],
        model: Optional[str] = None,
    ) -> dict:
        """
        Faithfulness: Is the answer grounded in the provided context?

        Uses LLM-as-judge to evaluate whether claims in the answer
        can be verified from the context.

        Args:
            answer: Generated answer text
            context_chunks: List of context chunk texts
            model: LLM model for evaluation

        Returns:
            Dictionary with score (0-1) and explanation
        """
        if not self.llm_service:
            raise ValueError("LLM service required for faithfulness metric")

        context = "\n\n---\n\n".join(context_chunks)

        prompt = f"""You are an expert judge evaluating the faithfulness of an AI-generated answer.

Faithfulness measures whether the answer is fully supported by the provided context.
An answer is faithful if all claims can be verified from the context.

CONTEXT:
{context}

ANSWER:
{answer}

Evaluate the faithfulness of the answer on a scale of 0.0 to 1.0:
- 1.0: All claims in the answer are directly supported by the context
- 0.7-0.9: Most claims are supported, minor unsupported details
- 0.4-0.6: Some claims are supported, some are not
- 0.1-0.3: Few claims are supported, mostly hallucinated
- 0.0: The answer contradicts the context or is completely unsupported

Respond in this exact format:
SCORE: <number between 0 and 1>
EXPLANATION: <brief explanation of your rating>"""

        generate_kwargs = dict(
            prompt=prompt,
            temperature=0.0,
            max_tokens=500,
        )
        if model is not None:
            generate_kwargs["model"] = model

        response = await self.llm_service.generate(**generate_kwargs)

        # LLM service returns dict with 'content' key
        text = response["content"] if isinstance(response, dict) else response

        # Parse response
        lines = text.strip().split("\n")
        score = 0.5  # default
        explanation = ""

        for line in lines:
            if line.startswith("SCORE:"):
                try:
                    score = float(line.replace("SCORE:", "").strip())
                    score = max(0.0, min(1.0, score))
                except ValueError:
                    pass
            elif line.startswith("EXPLANATION:"):
                explanation = line.replace("EXPLANATION:", "").strip()

        return {
            "score": score,
            "explanation": explanation,
        }

    async def answer_relevancy(
        self,
        query: str,
        answer: str,
        model: Optional[str] = None,
    ) -> dict:
        """
        Answer Relevancy: Does the answer address the question?

        Uses LLM-as-judge to evaluate how well the answer
        responds to the original query.

        Args:
            query: Original user query
            answer: Generated answer text
            model: LLM model for evaluation

        Returns:
            Dictionary with score (0-1) and explanation
        """
        if not self.llm_service:
            raise ValueError("LLM service required for answer relevancy metric")

        prompt = f"""You are an expert judge evaluating the relevancy of an AI-generated answer.

Answer relevancy measures whether the answer directly addresses the user's question.

QUESTION:
{query}

ANSWER:
{answer}

Evaluate the answer relevancy on a scale of 0.0 to 1.0:
- 1.0: The answer completely and directly addresses the question
- 0.7-0.9: The answer mostly addresses the question with minor gaps
- 0.4-0.6: The answer partially addresses the question
- 0.1-0.3: The answer barely addresses the question
- 0.0: The answer does not address the question at all

Respond in this exact format:
SCORE: <number between 0 and 1>
EXPLANATION: <brief explanation of your rating>"""

        generate_kwargs = dict(
            prompt=prompt,
            temperature=0.0,
            max_tokens=500,
        )
        if model is not None:
            generate_kwargs["model"] = model

        response = await self.llm_service.generate(**generate_kwargs)

        # LLM service returns dict with 'content' key
        text = response["content"] if isinstance(response, dict) else response

        # Parse response
        lines = text.strip().split("\n")
        score = 0.5  # default
        explanation = ""

        for line in lines:
            if line.startswith("SCORE:"):
                try:
                    score = float(line.replace("SCORE:", "").strip())
                    score = max(0.0, min(1.0, score))
                except ValueError:
                    pass
            elif line.startswith("EXPLANATION:"):
                explanation = line.replace("EXPLANATION:", "").strip()

        return {
            "score": score,
            "explanation": explanation,
        }

    # ==================== Convenience ====================

    async def evaluate_result(
        self,
        query: str,
        answer: str,
        context_chunks: list[str],
    ) -> dict:
        """
        Run all applicable generation metrics on a single result.

        Returns dict with faithfulness and answer_relevancy scores.
        Skips retrieval metrics (require ground truth).
        """
        metrics: dict = {}

        try:
            faith = await self.faithfulness(answer, context_chunks)
            metrics["faithfulness"] = faith["score"]
            metrics["faithfulness_explanation"] = faith["explanation"]
        except Exception as e:
            metrics["faithfulness_error"] = str(e)

        try:
            relevancy = await self.answer_relevancy(query, answer)
            metrics["answer_relevancy"] = relevancy["score"]
            metrics["answer_relevancy_explanation"] = relevancy["explanation"]
        except Exception as e:
            metrics["answer_relevancy_error"] = str(e)

        return metrics

    # ==================== Performance Metrics ====================

    def compute_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        model: str,
    ) -> float:
        """
        Compute cost in USD based on token usage.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: Model name for pricing

        Returns:
            Cost in USD
        """
        # Pricing per 1M tokens (as of 2024)
        pricing = {
            # OpenAI
            "gpt-4-turbo": {"input": 10.0, "output": 30.0},
            "gpt-4o": {"input": 5.0, "output": 15.0},
            "gpt-4o-mini": {"input": 0.15, "output": 0.6},
            "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
            # Anthropic
            "claude-3-opus": {"input": 15.0, "output": 75.0},
            "claude-3-sonnet": {"input": 3.0, "output": 15.0},
            "claude-3-haiku": {"input": 0.25, "output": 1.25},
            "claude-3-5-sonnet": {"input": 3.0, "output": 15.0},
            # Embeddings
            "text-embedding-3-small": {"input": 0.02, "output": 0.0},
            "text-embedding-3-large": {"input": 0.13, "output": 0.0},
        }

        # Default pricing if model not found
        model_pricing = pricing.get(model, {"input": 1.0, "output": 3.0})

        input_cost = (input_tokens / 1_000_000) * model_pricing["input"]
        output_cost = (output_tokens / 1_000_000) * model_pricing["output"]

        return input_cost + output_cost
