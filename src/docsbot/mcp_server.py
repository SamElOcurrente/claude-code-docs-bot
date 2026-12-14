"""MCP server (stdio) exposing the documentation to Claude Code."""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from .search import DocsIndex

mcp = FastMCP("docs")
index = DocsIndex(os.environ.get("DOCS_DIR", "docs"))


@mcp.tool()
def search_docs(query: str, k: int = 5) -> list[dict]:
    """Full-text search (BM25) over the documentation. Returns path, heading, line and a snippet.
    Use several short queries with different wording if the first one finds nothing."""
    return index.search(query, min(max(k, 1), 20))


@mcp.tool()
def read_doc(path: str, start_line: int = 1, max_lines: int = 200) -> str:
    """Read a document (path as returned by search_docs or list_docs), with line numbers."""
    return index.read(path, start_line, min(max_lines, 500))


@mcp.tool()
def list_docs() -> list[str]:
    """List every document in the collection."""
    return index.list()


@mcp.tool()
def reload_index() -> str:
    """Re-read the documentation folder after changes."""
    index.reload()
    return f"{len(index.chunks)} chunks from {len(index.list())} documents"


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
