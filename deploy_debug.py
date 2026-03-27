"""Debug用デプロイスクリプト -テスト"""

import os
import sys

import vertexai
from vertexai.preview.reasoning_engines import ReasoningEngine

# Root agent_debugをインポート
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from root_agent_debug import app

PROJECT_ID = "dsk-agentspace-trial"
LOCATION = "us-central1"
STAGING_BUCKET = "gs://jpy-frankfurter-mcp-agent-trial"

def deploy():
    vertexai.init(
        project=PROJECT_ID,
        location=LOCATION,
        staging_bucket=STAGING_BUCKET,
    )

    print(f"=== Debug Deploy ===")
    
    remote_app = ReasoningEngine.create(
        app,
        display_name="forex-analysis-agent-debug",
        description="Debug test",
    )

    print(f"✓ Success!")
    print(f"Resource Name: {remote_app.resource_name}")
    return remote_app

if __name__ == "__main__":
    deploy()
