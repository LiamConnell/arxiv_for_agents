"""MCP Server for arXiv CLI

Provides Model Context Protocol interface for searching and downloading arXiv papers.
Allows LLM assistants to search papers, download PDFs, and manage local paper collections.
"""

import logging
from typing import Optional, Annotated
from pathlib import Path

from fastmcp import FastMCP
from pydantic import Field

from arxiv.services import ArxivService
from arxiv.models import ArxivEntry, ArxivSearchResult

LOGGER = logging.getLogger(__name__)

# Initialize MCP server
mcp = FastMCP("arXiv CLI")

# Initialize arXiv service
arxiv_service = ArxivService(download_dir="./.arxiv", rate_limit_delay=3.0)


# ==================== Paper Search & Retrieval Tools ====================

@mcp.tool()
async def search_papers(
    query: Annotated[str, "Search query (supports field prefixes: ti:, au:, abs:, cat:)"],
    max_results: Annotated[int, Field(description="Maximum number of results (1-100)", ge=1, le=100)] = 10,
    start: Annotated[int, Field(description="Starting index for pagination", ge=0)] = 0,
    sort_by: Annotated[str, "Sort criterion (relevance, lastUpdatedDate, submittedDate)"] = "relevance",
    sort_order: Annotated[str, "Sort order (ascending, descending)"] = "descending"
) -> dict:
    """Search arXiv papers with advanced query syntax.

    Query supports field prefixes:
    - ti: - Title search (e.g., "ti:transformer")
    - au: - Author search (e.g., "au:Hinton")
    - abs: - Abstract search (e.g., "abs:neural networks")
    - cat: - Category search (e.g., "cat:cs.AI")
    - all: - All fields (default)

    Boolean operators: AND, OR, ANDNOT

    Examples:
    - "ti:machine learning" - Search in title
    - "au:Hinton AND cat:cs.AI" - Combined search
    - "abs:neural networks OR abs:deep learning" - OR search
    """
    try:
        result = arxiv_service.search(
            query=query,
            max_results=max_results,
            start=start,
            sort_by=sort_by,
            sort_order=sort_order
        )

        papers = []
        for entry in result.entries:
            papers.append({
                "id": entry.arxiv_id,
                "title": entry.title,
                "authors": [a.name for a in entry.authors],
                "published": entry.published.strftime("%Y-%m-%d"),
                "categories": entry.categories,
                "summary": entry.summary[:300] + "..." if len(entry.summary) > 300 else entry.summary,
                "pdf_url": entry.pdf_url
            })

        return {
            "total_results": result.total_results,
            "start_index": result.start_index,
            "items_per_page": result.items_per_page,
            "papers": papers
        }

    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
async def get_paper(
    arxiv_id: Annotated[str, "arXiv ID (e.g., '2301.12345', 'arXiv:2301.12345', '2301.12345v1')"],
    download_pdf: Annotated[bool, "Whether to download the PDF automatically"] = True,
    force_download: Annotated[bool, "Force download even if file exists locally"] = False
) -> dict:
    """Get detailed information about a specific arXiv paper.

    Returns complete metadata including abstract, authors, categories, and more.
    Optionally downloads the PDF to local storage.

    Accepts flexible ID formats:
    - 2301.12345
    - arXiv:2301.12345
    - 2301.12345v1 (with version)
    """
    try:
        entry = arxiv_service.get(
            arxiv_id=arxiv_id,
            download_pdf=download_pdf,
            force_download=force_download
        )

        result = {
            "id": entry.arxiv_id,
            "title": entry.title,
            "summary": entry.summary,
            "authors": [{"name": a.name, "affiliation": a.affiliation} for a in entry.authors],
            "published": entry.published.strftime("%Y-%m-%d"),
            "updated": entry.updated.strftime("%Y-%m-%d"),
            "primary_category": entry.primary_category,
            "categories": entry.categories,
            "pdf_url": entry.pdf_url,
            "comment": entry.comment,
            "journal_ref": entry.journal_ref,
            "doi": entry.doi
        }

        if download_pdf and entry.pdf_url:
            pdf_path = arxiv_service.download_dir / f"{entry.arxiv_id}.pdf"
            if pdf_path.exists():
                result["local_pdf_path"] = str(pdf_path)

        return result

    except ValueError as e:
        return {"error": str(e)}
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
async def download_paper(
    arxiv_id: Annotated[str, "arXiv ID to download"],
    force: Annotated[bool, "Force download even if file exists"] = False
) -> dict:
    """Download PDF for a specific arXiv paper.

    Downloads the PDF to the local download directory (./.arxiv by default).
    Returns the local file path upon success.
    """
    try:
        pdf_path = arxiv_service.download_pdf(arxiv_id=arxiv_id, force_download=force)

        if pdf_path:
            return {
                "arxiv_id": arxiv_id,
                "pdf_path": str(pdf_path),
                "size_mb": pdf_path.stat().st_size / (1024 * 1024),
                "message": f"Downloaded to {pdf_path}"
            }
        else:
            return {"error": "Failed to download PDF"}

    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
async def list_downloaded_papers() -> dict:
    """List all PDFs that have been downloaded to local storage.

    Returns a list of downloaded papers with file information.
    """
    download_dir = arxiv_service.download_dir

    if not download_dir.exists():
        return {
            "download_dir": str(download_dir),
            "papers": [],
            "total": 0,
            "message": "Download directory does not exist yet"
        }

    pdf_files = sorted(download_dir.glob("*.pdf"))

    papers = []
    for pdf_file in pdf_files:
        papers.append({
            "arxiv_id": pdf_file.stem,  # Filename without .pdf extension
            "filename": pdf_file.name,
            "size_mb": pdf_file.stat().st_size / (1024 * 1024),
            "path": str(pdf_file)
        })

    return {
        "download_dir": str(download_dir),
        "papers": papers,
        "total": len(papers)
    }


# ==================== Resources ====================

@mcp.resource("paper://{arxiv_id}")
async def get_paper_resource(arxiv_id: str) -> str:
    """Get paper metadata as a resource.

    Returns formatted paper information including title, authors, abstract, and metadata.
    """
    try:
        entry = arxiv_service.get(arxiv_id=arxiv_id, download_pdf=False)

        authors_str = ", ".join(a.name for a in entry.authors[:5])
        if len(entry.authors) > 5:
            authors_str += f" et al. ({len(entry.authors) - 5} more)"

        lines = [
            f"# {entry.title}",
            "",
            f"**arXiv ID:** {entry.arxiv_id}",
            f"**Authors:** {authors_str}",
            f"**Published:** {entry.published.strftime('%Y-%m-%d')}",
            f"**Categories:** {', '.join(entry.categories)}",
            f"**Primary Category:** {entry.primary_category}",
            ""
        ]

        if entry.comment:
            lines.append(f"**Comment:** {entry.comment}")
            lines.append("")

        if entry.journal_ref:
            lines.append(f"**Journal Reference:** {entry.journal_ref}")
            lines.append("")

        if entry.doi:
            lines.append(f"**DOI:** {entry.doi}")
            lines.append("")

        if entry.pdf_url:
            lines.append(f"**PDF URL:** {entry.pdf_url}")
            lines.append("")

        lines.append("## Abstract")
        lines.append("")
        lines.append(entry.summary)

        return "\n".join(lines)

    except Exception as e:
        return f"Error: {str(e)}"


@mcp.resource("downloads://list")
async def get_downloads_resource() -> str:
    """Get list of downloaded papers as a resource.

    Returns markdown-formatted list of all locally downloaded papers.
    """
    download_dir = arxiv_service.download_dir

    if not download_dir.exists():
        return "# Downloaded Papers\n\nNo papers downloaded yet."

    pdf_files = sorted(download_dir.glob("*.pdf"))

    if not pdf_files:
        return "# Downloaded Papers\n\nNo papers downloaded yet."

    lines = [
        "# Downloaded Papers",
        "",
        f"**Download Directory:** {download_dir}",
        f"**Total Papers:** {len(pdf_files)}",
        "",
        "| arXiv ID | Size (MB) | Filename |",
        "|----------|-----------|----------|"
    ]

    for pdf_file in pdf_files:
        size_mb = pdf_file.stat().st_size / (1024 * 1024)
        lines.append(f"| {pdf_file.stem} | {size_mb:.2f} | {pdf_file.name} |")

    return "\n".join(lines)


# ==================== Prompts ====================

@mcp.prompt()
def search_arxiv_prompt() -> str:
    """Prompt template for searching arXiv papers."""
    return """To search for academic papers on arXiv:

1. Use the search_papers tool with a query:
   search_papers(query="ti:machine learning", max_results=10)

2. Query syntax supports field prefixes:
   - ti: - Search in title
   - au: - Search by author name
   - abs: - Search in abstract
   - cat: - Search by category (e.g., cs.AI, cs.LG)
   - all: - Search all fields (default)

3. Combine queries with boolean operators:
   - AND - Both terms must appear
   - OR - Either term can appear
   - ANDNOT - Exclude the second term

4. Common arXiv categories:
   - cs.AI - Artificial Intelligence
   - cs.LG - Machine Learning
   - cs.CV - Computer Vision
   - cs.CL - Computational Linguistics
   - cs.NE - Neural and Evolutionary Computing
   - stat.ML - Machine Learning (Statistics)

Examples:
- search_papers(query="ti:transformer AND au:Vaswani")
- search_papers(query="abs:neural networks", max_results=20)
- search_papers(query="cat:cs.AI", sort_by="submittedDate")
"""


@mcp.prompt()
def download_paper_prompt() -> str:
    """Prompt template for downloading papers."""
    return """To download arXiv papers:

1. Search for papers first (if you don't have the arXiv ID):
   search_papers(query="your query")

2. Get detailed information and download PDF:
   get_paper(arxiv_id="2301.12345", download_pdf=True)

3. Or download directly if you have the arXiv ID:
   download_paper(arxiv_id="2301.12345")

4. List all downloaded papers:
   list_downloaded_papers()

5. Access paper as a resource:
   paper://2301.12345

Notes:
- PDFs are saved to ./.arxiv by default
- Use force=True to re-download existing files
- arXiv enforces a 3-second rate limit between requests
- IDs can be in formats: 2301.12345, arXiv:2301.12345, 2301.12345v1
"""


if __name__ == "__main__":
    # Run the MCP server
    mcp.run()
