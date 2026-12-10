# Reporting Agent — Hệ thống Adaptive Multi-Agent kiểm tra tính nhất quán Kiến trúc & Mã nguồn (Tích hợp RAG)

Module **Reporting Agent** trong kiến trúc **Adaptive Multi-Agent (5 Agents)** điều phối bằng LangGraph cho đề tài nghiên cứu khoa học sinh viên:
> *"Nghiên cứu Adaptive Multi-Agent nhằm đảm bảo tính nhất quán giữa kiến trúc phần mềm và mã nguồn"*

## 1. Vai trò trong kiến trúc hệ thống

Hệ thống tổng thể gồm 5 tác nhân phối hợp qua **Kho tri thức chung (JSON/Graph/DB)** và **LangGraph Orchestration**:

1. **Architecture Extraction Agent**: Đọc tài liệu kiến trúc + chiến lược quét → ghi raw findings.
2. **Code Analysis Agent**: Đọc mã nguồn + rule + chiến lược quét → ghi raw findings.
3. **Consistency Checking Agent**: Đối chiếu raw findings với rule → ghi raw metadata.
4. **Coordinator Agent**: Tổng hợp dữ liệu cũ + mới, quyết định vòng lặp thích nghi (retry / đổi chiến lược quét khi độ tin cậy thấp) → xuất `unified findings + delta`.
5. **Reporting Agent (module này — đã tích hợp RAG)**: Nhận output từ Coordinator Agent → chuẩn hóa dữ liệu, phân tích thống kê, truy xuất **RAG (TF-IDF + Cosine Similarity + SQLite cache)** từ `knowledge_base/` để bổ sung dẫn chiếu chuẩn kiến trúc mà **không làm sai lệch số liệu gốc**, và xuất bộ báo cáo (**Markdown, đồ thị Mermaid, CSV, JSON**).

## 2. Cấu trúc thư mục

```text
Reporting-Agent-1.0-main/
├── reporting_agent/
│   ├── __init__.py          # Package exports (ReportingAgent, KnowledgeBaseRAG, normalize_coordinator_output)
│   ├── agent.py             # LangGraph workflow (normalize -> analyze -> enrich_with_rag -> render) + fallback
│   ├── normalizer.py        # Chuẩn hóa envelope/alias từ Coordinator Agent
│   ├── analyzer.py          # Thống kê vi phạm, liên kết recommendation, sinh hướng theo dõi
│   ├── rag.py               # RAG (TF-IDF + Cosine Similarity + SQLite cache + optional LLM)
│   └── renderers.py         # Kết xuất Markdown report, đồ thị Mermaid và CSV
├── knowledge_base/
│   ├── layered_architecture.md
│   ├── dependency_inversion.md
│   ├── evidence_and_review_protocol.md
│   └── adaptive_conformance_governance.md
├── data/
│   ├── sample_coordinator_output.json
│   └── minimal_coordinator_output.json
├── docs/
│   └── INPUT_OUTPUT_CONTRACT.md
├── integration/
│   └── coordinator_integration_example.py
├── tests/
│   ├── test_reporting_agent.py
│   ├── test_renderers.py
│   ├── test_api.py
│   └── test_rag.py
├── interface.py             # FastAPI service (/health, /rag/status, /report, /report/save)
├── main.py                  # CLI entry point (--rag-mode deterministic|llm)
├── schemas_coordinator_output.json
├── pyproject.toml
└── requirements.txt
```

## 3. Cài đặt và chạy nhanh

Cài đặt thư viện (Python >= 3.11; core + RAG chạy thuần thư viện chuẩn Python nếu chưa cài `langgraph` hoặc `openai`):

```bash
pip install -r requirements.txt
```

### Chạy qua CLI (mặc định bật RAG deterministic)

```bash
python main.py --input data/sample_coordinator_output.json --output-dir reports
```

Các tùy chọn RAG bổ sung trên CLI:
```bash
# Chạy chế độ tổng hợp diễn giải bằng LLM (cần OPENAI_API_KEY trong .env)
python main.py --input data/sample_coordinator_output.json --rag-mode llm

# Tắt RAG nếu muốn chạy thuần deterministic 1.0
python main.py --input data/sample_coordinator_output.json --disable-rag
```

### Chạy qua FastAPI

```bash
uvicorn interface:app --reload --port 8000
```

### Chạy kiểm thử (Unit Tests)

```bash
pytest -v
```
