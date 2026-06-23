"""
QA Assistant MCP Server

Provides Claude with tools to:
- Read Jira user stories and Confluence documentation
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
        "You are a QA Assistant integrated with Jira and Confluence. "
        "Use the available tools to fetch user stories, search documentation, "
        "and generate professional QA artifacts including test scenarios, test cases, "
        "RTM, coverage analysis, and test summary reports."
    ),
)

from tools.jira_tools import register_jira_tools
from tools.confluence_tools import register_confluence_tools
from tools.testcase_tools import register_testcase_tools
from tools.report_tools import register_report_tools
from tools.gdrive_tools import register_gdrive_tools
from tools.change_impact_tools import register_change_impact_tools

register_jira_tools(mcp)
register_confluence_tools(mcp)
register_testcase_tools(mcp)
register_report_tools(mcp)
register_gdrive_tools(mcp)
register_change_impact_tools(mcp)


if __name__ == "__main__":
    transport = sys.argv[1] if len(sys.argv) > 1 else "stdio"
    mcp.run(transport=transport)
