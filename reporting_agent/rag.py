"""TF-IDF + Cosine Similarity RAG module with SQLite query cache for Reporting Agent.

Design contract:
- Retrieves relevant architecture guidelines from `knowledge_base/*.md`.
- Uses an SQLite cache keyed by the SHA-256 fingerprint of the knowledge base,
  top_k, and normalized query string so cache invalidates automatically when KB changes.
- Enriches findings with `rag_references` and `rag_interpretation` while strictly
  preserving all quantitative metrics, statuses, severities, and Coordinator data.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
from typing import Any


def _default_kb_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "knowledge_base"


def _default_cache_path() -> Path:
    return Path(__file__).resolve().parents[1] / ".rag_cache.sqlite3"


class KnowledgeBaseRAG:
    """Offline-capable TF-IDF & Cosine Similarity retriever with SQLite cache."""

    def __init__(
        self,
        kb_dir: str | Path | None = None,
        cache_db_path: str | Path | None = None,
        top_k: int = 2,
        mode: str = "deterministic",
        llm_client: Any = None,
        min_score: float = 0.05,
    ) -> None:
        self.kb_dir = Path(kb_dir) if kb_dir is not None else _default_kb_dir()
        self.cache_db_path = Path(cache_db_path) if cache_db_path is not None else _default_cache_path()
        self.top_k = max(1, int(top_k))
        self.mode = mode if mode in {"deterministic", "llm"} else "deterministic"
        self.llm_client = llm_client
        self.min_score = float(min_score)

        self.documents: list[dict[str, str]] = []
        self._idf: dict[str, float] = {}
        self._doc_vectors: list[dict[str, float]] = []
        self._kb_fingerprint: str = ""
        self._cache_hits: int = 0
        self._total_queries: int = 0

        self._init_cache()
        self.reload_index()

    def _init_cache(self) -> None:
        self.cache_db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.cache_db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rag_query_cache (
                    cache_key TEXT PRIMARY KEY,
                    kb_fingerprint TEXT NOT NULL,
                    query_text TEXT NOT NULL,
                    results_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return [tok for tok in re.findall(r"\w+", text.lower(), flags=re.UNICODE) if len(tok) > 1]

    def reload_index(self) -> None:
        """Load Markdown files from `kb_dir` and build TF-IDF index."""
        self.documents = []
        hasher = hashlib.sha256()

        if self.kb_dir.is_dir():
            md_files = sorted(self.kb_dir.glob("*.md"))
            for path in md_files:
                content = path.read_text(encoding="utf-8")
                hasher.update(path.name.encode("utf-8"))
                hasher.update(content.encode("utf-8"))
                lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
                title = lines[0].lstrip("#").strip() if lines else path.stem
                paragraphs = [
                    p.strip()
                    for p in content.split("\n\n")
                    if p.strip() and not p.strip().startswith("#")
                ]
                excerpt = paragraphs[0][:280] if paragraphs else content[:280]
                self.documents.append(
                    {
                        "doc_id": path.name,
                        "title": title,
                        "content": content,
                        "excerpt": excerpt,
                    }
                )

        self._kb_fingerprint = hasher.hexdigest()
        self._build_tfidf()

    def _build_tfidf(self) -> None:
        n_docs = len(self.documents)
        if n_docs == 0:
            self._idf = {}
            self._doc_vectors = []
            return

        tokenized_docs = [
            self._tokenize(f"{doc['title']} {doc['title']} {doc['content']}")
            for doc in self.documents
        ]
        df: Counter[str] = Counter()
        for tokens in tokenized_docs:
            for term in set(tokens):
                df[term] += 1

        self._idf = {
            term: math.log((1.0 + n_docs) / (1.0 + freq)) + 1.0
            for term, freq in df.items()
        }
        self._doc_vectors = [self._vectorize(tokens) for tokens in tokenized_docs]

    def _vectorize(self, tokens: list[str]) -> dict[str, float]:
        if not tokens:
            return {}
        tf = Counter(tokens)
        total = float(len(tokens))
        vec: dict[str, float] = {}
        for term, count in tf.items():
            idf = self._idf.get(term)
            if idf is not None:
                vec[term] = (count / total) * idf
        norm = math.sqrt(sum(val * val for val in vec.values()))
        if norm > 0:
            vec = {term: val / norm for term, val in vec.items()}
        return vec

    @staticmethod
    def _cosine_similarity(v1: dict[str, float], v2: dict[str, float]) -> float:
        if not v1 or not v2:
            return 0.0
        if len(v1) > len(v2):
            v1, v2 = v2, v1
        return sum(weight * v2.get(term, 0.0) for term, weight in v1.items())

    def retrieve(self, query: str) -> list[dict[str, Any]]:
        """Retrieve top-k knowledge base references using TF-IDF cosine similarity + SQLite cache."""
        self._total_queries += 1
        clean_query = " ".join(query.strip().split())
        if not clean_query or not self.documents:
            return []

        cache_key = hashlib.sha256(
            f"{self._kb_fingerprint}:{self.top_k}:{self.min_score}:{clean_query}".encode("utf-8")
        ).hexdigest()

        with sqlite3.connect(self.cache_db_path) as conn:
            row = conn.execute(
                "SELECT results_json FROM rag_query_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
            if row is not None:
                self._cache_hits += 1
                return json.loads(row[0])

        q_vec = self._vectorize(self._tokenize(clean_query))
        scored: list[tuple[float, dict[str, str]]] = []
        for doc, d_vec in zip(self.documents, self._doc_vectors):
            sim = self._cosine_similarity(q_vec, d_vec)
            if sim >= self.min_score:
                scored.append((sim, doc))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        results = [
            {
                "doc_id": doc["doc_id"],
                "title": doc["title"],
                "similarity_score": round(float(sim), 4),
                "excerpt": doc["excerpt"],
            }
            for sim, doc in scored[: self.top_k]
        ]

        with sqlite3.connect(self.cache_db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO rag_query_cache
                (cache_key, kb_fingerprint, query_text, results_json)
                VALUES (?, ?, ?, ?)
                """,
                (cache_key, self._kb_fingerprint, clean_query, json.dumps(results, ensure_ascii=False)),
            )
            conn.commit()

        return results

    def _get_llm_client(self) -> Any:
        if self.llm_client is not None:
            return self.llm_client
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            return None
        try:
            from openai import OpenAI  # type: ignore

            self.llm_client = OpenAI(api_key=api_key)
            return self.llm_client
        except Exception:
            return None

    def synthesize_interpretation(
        self,
        finding: dict[str, Any],
        references: list[dict[str, Any]],
        locked_statistics: dict[str, Any],
    ) -> str:
        """Produce a grounded architectural note without altering numeric metrics."""
        if not references:
            return ""

        ref_titles = ", ".join(f"{r['title']} ({r['doc_id']})" for r in references)
        if self.mode == "llm":
            client = self._get_llm_client()
            if client is not None:
                model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
                prompt = (
                    "Bạn là trợ lý tổng hợp báo cáo kiến trúc phần mềm. "
                    "Hãy viết 1-2 câu diễn giải ngắn gọn bằng tiếng Việt về ý nghĩa kiến trúc của finding dưới đây "
                    "dựa trên tài liệu tham chiếu từ Knowledge Base. "
                    "TUYỆT ĐỐI KHÔNG thay đổi các con số thống kê gốc và KHÔNG bịa đặt code sửa lỗi.\n"
                    f"Finding: {finding.get('finding_id')} ({finding.get('status')}) - {finding.get('title')}: {finding.get('description')}\n"
                    f"Knowledge Base References: {json.dumps(references, ensure_ascii=False)}\n"
                    f"Locked Statistics (read-only): {json.dumps(locked_statistics, ensure_ascii=False)}"
                )
                try:
                    resp = client.chat.completions.create(
                        model=model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.1,
                        max_tokens=180,
                    )
                    text = (resp.choices[0].message.content or "").strip()
                    if text:
                        return text
                except Exception:
                    pass

        top = references[0]
        return f"Dẫn chiếu chuẩn kiến trúc từ [{ref_titles}]: {top['excerpt']}"

    def enrich_analysis(self, analysis: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
        """Enrich `analysis` with RAG citations while keeping all metrics immutable."""
        # Snapshot locked metrics to guarantee zero numeric mutation
        locked_statistics = json.loads(json.dumps(analysis["statistics"]))
        arch = analysis.get("architecture_summary") or {}
        arch_style = arch.get("architecture_style", "")

        enriched_findings: list[dict[str, Any]] = []
        findings_with_rag = 0

        for finding in analysis["findings"]:
            updated = dict(finding)
            query_parts = [
                arch_style,
                finding.get("status", ""),
                finding.get("title", ""),
                finding.get("description", ""),
                finding.get("rule_description", ""),
                finding.get("source_layer", ""),
                finding.get("target_layer", ""),
                finding.get("source_component", ""),
                finding.get("target_component", ""),
            ]
            query = " ".join(part for part in query_parts if part)
            refs = self.retrieve(query)
            interpretation = self.synthesize_interpretation(finding, refs, locked_statistics)

            updated["rag_references"] = refs
            updated["rag_interpretation"] = interpretation
            if refs:
                findings_with_rag += 1
            enriched_findings.append(updated)

        enriched_analysis = dict(analysis)
        enriched_analysis["findings"] = enriched_findings
        # Restore exact locked statistics snapshot
        enriched_analysis["statistics"] = locked_statistics
        enriched_analysis["rag_summary"] = {
            "enabled": True,
            "mode": self.mode,
            "kb_dir": str(self.kb_dir),
            "kb_fingerprint": self._kb_fingerprint[:16],
            "indexed_documents": len(self.documents),
            "findings_enriched": findings_with_rag,
            "total_queries": self._total_queries,
            "cache_hits": self._cache_hits,
            "metrics_preserved": True,
        }
        return enriched_analysis
