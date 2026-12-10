"""Reporting Agent package for Adaptive Multi-Agent Architecture Conformance."""
from .agent import ReportingAgent
from .normalizer import InputValidationError, normalize_coordinator_output
from .rag import KnowledgeBaseRAG

__all__ = [
    "ReportingAgent",
    "KnowledgeBaseRAG",
    "normalize_coordinator_output",
    "InputValidationError",
]
__version__ = "1.1.0"
