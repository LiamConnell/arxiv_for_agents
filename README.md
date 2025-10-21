# arXiv CLI

A Python command-line interface for searching and downloading papers from arXiv.org.

## Features

- **Search** arXiv papers by title, author, abstract, category, and more
- **Download** PDFs automatically with local caching
- **Typed responses** using Pydantic models for clean data handling
- **Rate limiting** built-in to respect arXiv API guidelines
- **Comprehensive tests** with 26 integration tests (no mocking)

## Installation

### Option 1: Install as a Package (Recommended)

Install the package locally so you can use the `arxiv` command directly:

```bash
# Install in editable mode
uv pip install -e .

# Now you can use the arxiv command
arxiv --help
```

### Option 2: Install from Source

```bash
# Install dependencies
uv pip install -r requirements.txt

# Use as a Python module
uv run python -m arxiv --help
```

### Verify Installation

```bash
# If installed as package
arxiv --help

# Or if using as module
uv run python -m arxiv --help
```

## Usage

**Note:** If you installed as a package, use `arxiv` directly. Otherwise, use `uv run python -m arxiv`.

### Search Papers

Search by title:
```bash
# Using installed package
arxiv search "ti:attention is all you need"

# Or using as module
uv run python -m arxiv search "ti:attention is all you need"
```

Search by author:
```bash
arxiv search "au:Hinton" --max-results 20
```

Search by category:
```bash
arxiv search "cat:cs.AI" --max-results 10
```

Combined search:
```bash
arxiv search "ti:transformer AND au:Vaswani"
```

### Get Specific Paper

Get paper metadata and download PDF:
```bash
arxiv get 1706.03762
```

Get metadata only (no download):
```bash
arxiv get 1706.03762 --no-download
```

Force re-download:
```bash
arxiv get 1706.03762 --force
```

### Download PDF

Download just the PDF:
```bash
arxiv download 1706.03762
```

### List Downloaded PDFs

```bash
arxiv list-downloads
```

### JSON Output

Get results as JSON for scripting:
```bash
arxiv search "ti:neural" --json
arxiv get 1706.03762 --json --no-download
```

## Search Query Syntax

The arXiv API supports field-specific searches:

- `ti:` - Title
- `au:` - Author
- `abs:` - Abstract
- `cat:` - Category (e.g., cs.AI, cs.LG)
- `all:` - All fields (default)

You can combine searches with `AND`, `OR`, and `ANDNOT`:

```bash
arxiv search "ti:neural AND cat:cs.LG"
arxiv search "au:Hinton OR au:Bengio"
```

## Download Directory

PDFs are downloaded to `./.arxiv` by default. Change this with:

```bash
arxiv --download-dir ./papers search "ti:transformer"
```

## Architecture

### Module Structure

```
arxiv/
├── __init__.py       # Package exports
├── __main__.py       # CLI entry point
├── cli.py            # Click commands
├── models.py         # Pydantic models
└── services.py       # API client service

tests/
└── test_services.py  # Integration tests (26 tests)
```

### Pydantic Models

All API responses are typed using Pydantic:

```python
from arxiv import ArxivService

service = ArxivService()
result = service.search("ti:neural", max_results=5)

# result is typed as ArxivSearchResult
print(f"Total: {result.total_results}")

for entry in result.entries:
    # entry is typed as ArxivEntry
    print(f"{entry.arxiv_id}: {entry.title}")
    print(f"Authors: {', '.join(a.name for a in entry.authors)}")
```

### Key Models

- **ArxivSearchResult**: Search results with metadata
  - `total_results`: Total matching papers
  - `entries`: List of ArxivEntry objects

- **ArxivEntry**: Individual paper
  - `arxiv_id`: Clean ID (e.g., "1706.03762")
  - `title`, `summary`: Paper metadata
  - `authors`: List of Author objects
  - `categories`: Subject categories
  - `pdf_url`: Direct PDF link
  - `published`, `updated`: Datetime objects

- **Author**: Paper author
  - `name`: Author name
  - `affiliation`: Optional affiliation

## Testing

Run all 26 integration tests (makes real API calls):

```bash
uv run pytest tests/test_services.py -v
```

Run specific test class:

```bash
uv run pytest tests/test_services.py::TestArxivServiceSearch -v
```

The tests are integration tests that hit the real arXiv API, ensuring the service works with actual data.

## API Rate Limiting

The service enforces a 3-second delay between API requests by default (arXiv's recommendation). You can adjust this:

```python
from arxiv import ArxivService

service = ArxivService(rate_limit_delay=5.0)  # 5 seconds
```

## Examples

### Python API

```python
from arxiv import ArxivService

# Initialize service
service = ArxivService(download_dir="./papers")

# Search
results = service.search(
    query="ti:attention is all you need",
    max_results=5,
    sort_by="relevance"
)

print(f"Found {results.total_results} papers")
for entry in results.entries:
    print(f"- {entry.title}")

# Get specific paper
entry = service.get("1706.03762", download_pdf=True)
print(f"Downloaded: {entry.title}")

# Just download PDF
pdf_path = service.download_pdf("1706.03762")
print(f"PDF saved to: {pdf_path}")
```

### CLI Examples

```bash
# Find recent papers in a category
arxiv search "cat:cs.AI" \
  --max-results 10 \
  --sort-by submittedDate \
  --sort-order descending

# Search and output as JSON for processing
arxiv search "ti:transformer" --json | jq '.entries[].title'

# Batch download multiple papers
for id in 1706.03762 1810.04805 2010.11929; do
  arxiv download $id
done
```

## Development

The codebase follows these principles:

1. **Type safety**: Pydantic models for all API responses
2. **Clean architecture**: Separation of CLI, service, and models
3. **Real tests**: Integration tests with actual API calls (no mocks)
4. **Rate limiting**: Respects arXiv API guidelines
5. **Caching**: Automatic local caching to avoid re-downloads

## arXiv API Reference

- Base URL: https://export.arxiv.org/api/query
- Format: Atom XML
- Rate limit: 3 seconds between requests (recommended)
- Documentation: https://info.arxiv.org/help/api/user-manual.html

## License

This is a personal project for interacting with arXiv's public API.
