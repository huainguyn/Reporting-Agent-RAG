"""FastAPI interface for the independent Reporting Agent (with RAG support)."""
from __future__ import annotations
from typing import Any
from fastapi import FastAPI, HTTPException
from reporting_agent import ReportingAgent

app = FastAPI(
    title="Reporting Agent API",
    description="Nhận output của Coordinator Agent, tổng hợp findings, truy xuất RAG từ Kho tri thức và xuất báo cáo.",
    version="1.1.0",
)
agent = ReportingAgent()


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "agent": "ReportingAgent",
        "version": "1.1.0",
        "rag_enabled": agent.enable_rag,
        "rag_indexed_docs": len(agent.rag.documents) if agent.rag else 0,
    }


@app.get("/rag/status")
def rag_status() -> dict[str, Any]:
    if not agent.rag:
        return {"enabled": False}
    return {
        "enabled": True,
        "mode": agent.rag.mode,
        "kb_dir": str(agent.rag.kb_dir),
        "indexed_documents": [
            {"doc_id": d["doc_id"], "title": d["title"]}
            for d in agent.rag.documents
        ],
    }


@app.post("/report")
def create_report(payload: dict[str, Any]) -> dict[str, Any]:
    result = agent.run(payload)
    if result.get("status") != "SUCCESS":
        raise HTTPException(status_code=422, detail=result)
    return result


@app.post("/report/save")
def create_and_save_report(payload: dict[str, Any]) -> dict[str, Any]:
    result = agent.run(payload)
    if result.get("status") != "SUCCESS":
        raise HTTPException(status_code=422, detail=result)
    paths = agent.save_artifacts(result, "reports/api")
    return {"status": "SUCCESS", "assessment": result["overall_assessment"], "artifacts": paths}
