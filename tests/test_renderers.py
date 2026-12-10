from reporting_agent import ReportingAgent


def test_markdown_contains_limitations_and_csv_columns():
    result = ReportingAgent().run({
        "project_id": "p", "run_id": "r",
        "findings": [{"id": "F-1", "status": "VIOLATION", "source": "A", "target": "B"}],
    })
    assert "không tự quét mã nguồn" in result["report_markdown"]
    assert "finding_id" in result["findings_csv"]
    assert "recommendation_id" in result["recommendations_csv"]
    assert "F-1" in result["graph_mermaid"]
    assert "Architectural dependency map" in result["graph_mermaid"]


def test_csv_escapes_values_that_look_like_spreadsheet_formulas():
    result = ReportingAgent().run({
        "findings": [{"id": "F-1", "status": "VIOLATION", "description": "=HYPERLINK('bad')"}],
    })
    assert "'=HYPERLINK" in result["findings_csv"]


def test_markdown_renders_architecture_summary_and_delta():
    result = ReportingAgent().run({
        "project_id": "arch-demo",
        "run_id": "run-2",
        "architecture_summary": {
            "architecture_style": "Layered Architecture",
            "layers": ["Presentation", "Service", "Data"],
        },
        "delta": {
            "previous_run_id": "run-1",
            "adaptive_iterations": 2,
            "scan_strategy": "deep_ast_trace",
            "new_findings": ["VIO-10"],
            "resolved_findings": ["VIO-01"],
            "persisting_findings": [],
        },
        "findings": [
            {
                "id": "VIO-10",
                "status": "VIOLATION",
                "source_module": "WebController",
                "target_module": "UserDao",
                "source_layer": "Presentation",
                "target_layer": "Data",
            }
        ],
    })
    assert "Layered Architecture" in result["report_markdown"]
    assert "deep_ast_trace" in result["report_markdown"]
    assert "VIO-01" in result["report_markdown"]
    assert "[Presentation] WebController" in result["report_markdown"]
    assert result["statistics"]["violations_by_layer_pair"] == {"Presentation -> Data": 1}
