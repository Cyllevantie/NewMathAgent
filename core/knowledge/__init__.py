"""Lightweight local structured knowledge base search."""

from core.knowledge.search import KnowledgeCard, KnowledgeSearchResult, load_knowledge_index, search_knowledge

__all__ = [
    "KnowledgeCard",
    "KnowledgeSearchResult",
    "load_knowledge_index",
    "search_knowledge",
]
