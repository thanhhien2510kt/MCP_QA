"""
QA Assistant MCP Server

Provides Claude Desktop / Claude Code with tools to:
- Read Jira user stories and Confluence documentation
- Read SRS documents (.docx, .xlsx, Google Docs, Sheets) from Google Drive
- Generate test scenarios, test cases, RTM, coverage analysis, and test summary reports
"""
from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv(Path(__file__).parent / ".env")

mcp = FastMCP(
    name="QA Assistant",
    instructions=(
        "You are a QA Assistant integrated with Jira, Confluence, and Google Drive. "
        "Use the available tools to fetch user stories, search documentation, "
        "read SRS documents from Google Drive, and generate professional QA artifacts "
        "including test scenarios, test cases, RTM, coverage analysis, and test summary reports."
    ),
)

from tools.jira_tools import register_jira_tools
from tools.confluence_tools import register_confluence_tools
from tools.testcase_tools import register_testcase_tools
from tools.report_tools import register_report_tools
from tools.mongodb_tools import register_mongodb_tools
from tools.mssql_tools import register_mssql_tools

register_jira_tools(mcp)
register_confluence_tools(mcp)
register_testcase_tools(mcp)
register_report_tools(mcp)
register_mongodb_tools(mcp)
register_mssql_tools(mcp)


if __name__ == "__main__":
    transport = sys.argv[1] if len(sys.argv) > 1 else "stdio"
    mcp.run(transport=transport)
