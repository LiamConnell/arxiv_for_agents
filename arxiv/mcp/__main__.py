"""MCP Server entry point

Run with: python -m arxiv.mcp
"""

from arxiv.mcp.server import mcp


def main():
    """Main entry point for the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
