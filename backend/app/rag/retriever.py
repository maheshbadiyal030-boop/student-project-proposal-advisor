from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np
from langchain_core.documents import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.models import DepartmentGuideline, ResourceItem


@dataclass
class RetrievedEvidence:
    source_id: str
    kind: str  # guideline | rubric | resource
    title: str
    status: Optional[str]
    score: float
    content: str
    metadata: dict


class DepartmentKnowledgeRetriever:
    """
    Hybrid RAG retriever built over live PostgreSQL/SQLite Departmental Guidelines,
    Evaluation Rubric, and Resource Catalogue records.
    Combines TF-IDF cosine similarity with keyword overlap so retrieval is strictly
    grounded in supplied records and works deterministically with or without external
    embedding APIs.
    """

    def __init__(self, db: Session):
        self.resources: List[ResourceItem] = db.query(ResourceItem).order_by(ResourceItem.code).all()
        self.guidelines: List[DepartmentGuideline] = (
            db.query(DepartmentGuideline).order_by(DepartmentGuideline.code).all()
        )
        self.documents: List[Document] = []
        self._build_documents()
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.matrix = None
        if self.documents:
            self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self.matrix = self.vectorizer.fit_transform([doc.page_content for doc in self.documents])

    def _build_documents(self) -> None:
        for g in self.guidelines:
            kw_text = ", ".join(g.keywords or [])
            content = (
                f"[{g.code}] ({g.kind.upper()} - {g.category}) {g.title}. "
                f"{g.description} Max Points: {g.max_points}. Keywords: {kw_text}"
            )
            self.documents.append(
                Document(
                    page_content=content,
                    metadata={
                        "source_id": g.code,
                        "kind": g.kind,
                        "title": g.title,
                        "category": g.category,
                        "status": "mandatory" if g.mandatory else "optional",
                        "max_points": g.max_points,
                        "weight_percent": g.weight_percent,
                        "keywords": g.keywords or [],
                    },
                )
            )

        for r in self.resources:
            kw_text = ", ".join(r.keywords or [])
            alt = f" Alternatives: {r.alternative_suggestions}" if r.alternative_suggestions else ""
            content = (
                f"[{r.code}] (RESOURCE - {r.category.upper()} | STATUS: {r.status.upper()}) {r.name}. "
                f"Quantity: {r.quantity}. Specs: {r.specifications} Constraints: {r.constraints} "
                f"Cost Limit: {r.cost_limit or 'N/A'}. Location: {r.location}.{alt} Keywords: {kw_text}"
            )
            self.documents.append(
                Document(
                    page_content=content,
                    metadata={
                        "source_id": r.code,
                        "kind": "resource",
                        "title": r.name,
                        "category": r.category,
                        "status": r.status,
                        "quantity": r.quantity,
                        "cost_limit": r.cost_limit,
                        "alternative_suggestions": r.alternative_suggestions,
                        "keywords": r.keywords or [],
                    },
                )
            )

    def retrieve(
        self,
        query: str,
        top_k: int = 8,
        kinds: Optional[List[str]] = None,
    ) -> List[RetrievedEvidence]:
        if not self.documents or self.vectorizer is None or self.matrix is None:
            return []

        q_lower = query.lower()
        q_vec = self.vectorizer.transform([query])
        cos_scores = cosine_similarity(q_vec, self.matrix).flatten()

        scored: List[Tuple[float, Document]] = []
        for idx, doc in enumerate(self.documents):
            if kinds and doc.metadata.get("kind") not in kinds:
                continue
            kw_hits = sum(
                1 for kw in (doc.metadata.get("keywords") or []) if kw.lower() in q_lower
            )
            score = float(cos_scores[idx]) + min(0.6, kw_hits * 0.18)
            scored.append((score, doc))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        results: List[RetrievedEvidence] = []
        for score, doc in scored[:top_k]:
            results.append(
                RetrievedEvidence(
                    source_id=doc.metadata["source_id"],
                    kind=doc.metadata["kind"],
                    title=doc.metadata["title"],
                    status=doc.metadata.get("status"),
                    score=round(score, 4),
                    content=doc.page_content,
                    metadata=doc.metadata,
                )
            )
        return results

    def format_context_block(self, evidences: List[RetrievedEvidence]) -> str:
        lines = []
        for ev in evidences:
            lines.append(f"- {ev.content}")
        return "\n".join(lines)

    def get_all_rubric_criteria(self) -> List[DepartmentGuideline]:
        return [g for g in self.guidelines if g.kind == "rubric"]

    def get_all_guidelines(self) -> List[DepartmentGuideline]:
        return [g for g in self.guidelines if g.kind == "guideline"]

    def get_all_resources(self) -> List[ResourceItem]:
        return self.resources
