"""MCP (Model Context Protocol) server for arXiv CLI.

Provides LLM assistants with tools to search and download arXiv papers.
"""

from arxiv.mcp.server import mcp

__all__ = ["mcp"]
