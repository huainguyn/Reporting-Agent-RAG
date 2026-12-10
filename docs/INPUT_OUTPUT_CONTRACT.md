# Hợp đồng dữ liệu giữa Coordinator Agent và Reporting Agent

## 1. Vị trí trong kiến trúc Adaptive Multi-Agent (5 Agents)

Trong hệ thống LangGraph Orchestration gồm 5 tác nhân chuyên biệt:

1. **Architecture Extraction Agent**: Trích xuất kiến trúc mục tiêu từ tài liệu kiến trúc và ghi raw findings vào kho tri thức chung.
2. **Code Analysis Agent**: Phân tích mã nguồn thực tế theo rule và chiến lược quét từ kho tri thức chung.
3. **Consistency Checking Agent**: Đối chiếu dữ liệu từ hai tác nhân trên với rule kiến trúc, ghi raw metadata vào kho tri thức chung.
4. **Coordinator Agent**: Đọc dữ liệu cũ + dữ liệu mới từ kho tri thức chung, thực hiện vòng lặp thích nghi (Adaptive loop / retry / thay đổi chiến lược quét khi độ tin cậy thấp), ghi `unified findings + delta` và chuyển kết quả tổng hợp sang **Reporting Agent**.
5. **Reporting Agent**: Tiếp nhận output từ Coordinator Agent và xuất **Báo cáo (Markdown/JSON), Đồ thị (Mermaid), Bảng dữ liệu (CSV) và Đề xuất sửa**.

## 2. Nguyên tắc thiết kế

- Input của Reporting Agent là **output cuối cùng do Coordinator Agent phát ra**.
- Reporting Agent không đọc trực tiếp kho tri thức, không gọi lại các agent phân tích trước đó và không tự suy diễn thêm kết quả phân tích.
- Những recommendations do Coordinator cung cấp được giữ nguyên nội dung, chỉ chuẩn hóa cấu trúc để hiển thị và liên kết với finding.
- Nếu thiếu recommendation cho một `VIOLATION`, Reporting Agent chỉ phát sinh một **hướng theo dõi quy trình**, không tự bịa ra cách sửa kỹ thuật.

## 3. Input JSON khuyến nghị

```json
{
  "schema_version": "1.0.0",
  "project_id": "demo-ecommerce",
  "project_name": "Demo E-commerce",
  "run_id": "run-2026-001",
  "status": "COMPLETED",
  "summary": "Coordinator summary",
  "architecture_summary": {
    "architecture_style": "Layered Architecture",
    "layers": ["Presentation", "Service", "Data"]
  },
  "delta": {
    "previous_run_id": "run-2026-000",
    "adaptive_iterations": 2,
    "scan_strategy": "deep_dependency_trace",
    "new_findings": ["VIO-001"],
    "resolved_findings": [],
    "persisting_findings": []
  },
  "findings": [
    {
      "issue_id": "VIO-001",
      "status": "VIOLATION",
      "severity": "HIGH",
      "confidence": 0.94,
      "source_module": "UserController",
      "target_module": "UserRepository",
      "source_layer": "Presentation",
      "target_layer": "Data",
      "rule_id": "RULE-03",
      "rule_description": "Presentation must not access Data directly",
      "description": "A dependency violates the layer rule",
      "evidence": [
        {
          "file_path": "src/UserController.java",
          "line_start": 24,
          "line_end": 25,
          "description": "Direct repository reference"
        }
      ]
    }
  ],
  "recommendations": [
    {
      "recommendation_id": "REC-001",
      "related_finding_id": "VIO-001",
      "title": "Review dependency direction",
      "priority": "HIGH",
      "recommended_action": {
        "approach": "Coordinator-authored action",
        "steps": ["Inspect evidence", "Agree remediation plan"]
      },
      "requires_human_review": true
    }
  ],
  "unresolved_items": [],
  "metadata": {"coordinator_version": "0.1.0"}
}
```

## 4. Finding status

| Status | Ý nghĩa trong báo cáo | Disposition |
|---|---|---|
| `VIOLATION` | Coordinator kết luận có vi phạm | `REMEDIATION_REQUIRED` |
| `REVIEW` | Chưa đủ cơ sở kết luận | `HUMAN_REVIEW_REQUIRED` |
| `COMPLIANT` | Coordinator kết luận tuân thủ | `NO_ACTION_REQUIRED` |
| Khác/thiếu | Không nhận diện được trạng thái | `CLASSIFICATION_REQUIRED` |

## 5. Liên kết Recommendation–Finding

Reporting Agent ưu tiên các trường:

- `related_finding_ids`: danh sách ID findings.
- `related_finding_id`: một ID finding.
- Các alias: `related_issue_id`, `related_issue_ids`, `issue_id`, `finding_id`, `target_finding_id`.

Recommendation không có liên kết được xếp vào danh sách `unlinked_recommendations`. Recommendation tham chiếu ID không tồn tại sẽ được giữ lại và tạo warning, không tự gắn sang finding khác.

## 6. Các envelope/alias được hỗ trợ

- Payload trực tiếp: `{ "project_id": ..., "findings": [...] }`.
- Bọc ngoài: `{ "coordinator_output": { ... } }`, `{ "coordinator_result": { ... } }`, `{ "result": { ... } }`, `{ "output": { ... } }`, `{ "data": { ... } }`.
- Findings alias: `issues`, `unified_findings`, `consistency_findings`.
- Findings lồng trong: `consistency_result`, `consistency`, `consistency_check_result`, `consistency_check`, `analysis_result`, `aggregated_result`, `results`.
- Recommendation có thể nằm trong `recommendation_result.recommendations` hoặc `recommendation_output.recommendations`.
- Dữ liệu bổ sung tùy chọn từ Coordinator: `architecture_summary` và `delta` (`new_findings`, `resolved_findings`, `persisting_findings`, `adaptive_iterations`, `scan_strategy`).

## 7. Output

`ReportingAgent.run(payload)` trả về object gồm:

- `overall_assessment`: `ATTENTION_REQUIRED`, `REVIEW_REQUIRED`, `COMPLIANT`, `NO_FINDINGS_REPORTED`, `PARTIAL_DATA`, `SOURCE_FAILED` hoặc `INSUFFICIENT_DATA`.
- `architecture_summary` & `delta_summary`: thông tin kiến trúc mục tiêu và biến động qua các vòng thích nghi (nếu Coordinator cung cấp).
- `statistics`: đếm findings theo status/severity, vi phạm theo cặp layer (`violations_by_layer_pair`), recommendation coverage, evidence và unresolved items.
- `findings`: danh sách đã chuẩn hóa, severity mặc định nếu thiếu, recommendation IDs, disposition.
- `recommendations`: các recommendation từ Coordinator.
- `generated_guidance`: hướng theo dõi quy trình được Reporting Agent sinh theo rule, không phải technical fix.
- `warnings`: lỗi liên kết hoặc vấn đề chất lượng dữ liệu.
- `report_markdown`, `graph_mermaid`, `findings_csv`, `recommendations_csv`.

## 8. Tích hợp RAG (Retrieval-Augmented Generation)

- Module `reporting_agent/rag.py` (`KnowledgeBaseRAG`) truy xuất tài liệu chuẩn kiến trúc từ thư mục `knowledge_base/*.md` bằng thuật toán **TF-IDF + Cosine Similarity** và lưu cache trên **SQLite** (tự động vô hiệu hóa cache khi SHA-256 của thư mục `knowledge_base` thay đổi).
- Mỗi finding sau bước phân tích sẽ được bổ sung:
  - `rag_references`: danh sách tài liệu khớp nhất (`doc_id`, `title`, `similarity_score`, `excerpt`).
  - `rag_interpretation`: câu diễn giải ngữ cảnh kiến trúc từ tài liệu tham chiếu (chế độ `deterministic` mặc định chạy offline, hoặc `llm` nếu truyền `--rag-mode llm` kèm `OPENAI_API_KEY`).
- **Ràng buộc toàn vẹn số liệu:** RAG chỉ bổ sung ngữ cảnh tham chiếu, **tuyệt đối không thay đổi** `statistics`, `overall_assessment`, `confidence`, `status`, `severity` hay `recommendations` do Coordinator Agent cung cấp.
