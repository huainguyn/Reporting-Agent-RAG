import json
from pathlib import Path
from types import SimpleNamespace

from reporting_agent import ReportingAgent, KnowledgeBaseRAG

BASE = Path(__file__).resolve().parents[1]


def sample():
    return json.loads((BASE / "data" / "sample_coordinator_output.json").read_text(encoding="utf-8"))


def test_rag_retrieves_layered_architecture_doc_and_caches(tmp_path):
    cache_db = tmp_path / "rag_cache.sqlite3"
    rag = KnowledgeBaseRAG(kb_dir=BASE / "knowledge_base", cache_db_path=cache_db, top_k=2)

    refs1 = rag.retrieve("Layered Architecture Presentation phụ thuộc trực tiếp vào Data UserRepository")
    assert len(refs1) >= 1
    assert refs1[0]["doc_id"] == "layered_architecture.md"
    assert refs1[0]["similarity_score"] > 0.1
    assert rag._cache_hits == 0

    # Identical query must hit SQLite cache
    refs2 = rag.retrieve("Layered Architecture Presentation phụ thuộc trực tiếp vào Data UserRepository")
    assert refs2 == refs1
    assert rag._cache_hits == 1


def test_rag_enriches_report_without_mutating_coordinator_metrics(tmp_path):
    cache_db = tmp_path / "rag_cache.sqlite3"
    baseline = ReportingAgent(enable_rag=False).run(sample())
    enriched = ReportingAgent(
        kb_dir=BASE / "knowledge_base",
        cache_db_path=cache_db,
        enable_rag=True,
        rag_mode="deterministic",
    ).run(sample())

    # Exact quantitative metrics and assessments must remain 100% identical
    assert enriched["statistics"] == baseline["statistics"]
    assert enriched["overall_assessment"] == baseline["overall_assessment"]
    assert enriched["rag_summary"]["enabled"] is True
    assert enriched["rag_summary"]["metrics_preserved"] is True
    assert enriched["rag_summary"]["indexed_documents"] == 4
    assert enriched["rag_summary"]["findings_enriched"] >= 2

    # First finding (VIO-001) should cite layered_architecture.md
    vio_finding = enriched["findings"][0]
    assert vio_finding["finding_id"] == "VIO-001"
    assert any(r["doc_id"] == "layered_architecture.md" for r in vio_finding["rag_references"])
    assert "Dẫn chiếu tri thức kiến trúc (RAG" in enriched["report_markdown"]


def test_rag_llm_mode_uses_client_and_preserves_metrics(tmp_path):
    cache_db = tmp_path / "rag_cache.sqlite3"

    class DummyCompletions:
        def create(self, **kwargs):
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Diễn giải chuẩn từ LLM dựa trên KB."))]
            )

    dummy_client = SimpleNamespace(chat=SimpleNamespace(completions=DummyCompletions()))
    agent = ReportingAgent(
        kb_dir=BASE / "knowledge_base",
        cache_db_path=cache_db,
        enable_rag=True,
        rag_mode="llm",
        llm_client=dummy_client,
    )
    result = agent.run(sample())
    assert result["rag_summary"]["mode"] == "llm"
    assert result["findings"][0]["rag_interpretation"] == "Diễn giải chuẩn từ LLM dựa trên KB."
    assert result["statistics"]["total_findings"] == 3
