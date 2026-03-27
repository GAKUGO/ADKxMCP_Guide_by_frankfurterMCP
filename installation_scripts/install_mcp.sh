#!/bin/bash
set -e

echo "=== Installing MCP Forex Server dependencies ==="

# Install the MCP SDK and httpx (needed for FastMCP)
pip install "mcp[cli]>=1.0.0" httpx

echo "=== MCP Forex Server installation complete ==="
