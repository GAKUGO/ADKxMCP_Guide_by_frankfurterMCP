"""Vertex AI Agent Engine へデプロイするスクリプト。"""

from __future__ import annotations

import os

import vertexai
from dotenv import load_dotenv
from vertexai.agent_engines import AgentEngine, ModuleAgent

from root_agent import agent_app
from forex_agent.agent import root_agent


load_dotenv()

PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "dsk-agentspace-trial")  # 別案件では GCP プロジェクト ID へ置換。
LOCATION = os.environ.get("GCP_LOCATION", "us-central1")  # デプロイリージョン。別リージョンを使うなら置換。
STAGING_BUCKET = os.environ.get(
    "GCP_STAGING_BUCKET", "gs://jpy-frankfurter-mcp-agent-trial"
)  # 配布物を置く GCS バケット。別案件の staging bucket へ置換。
DISPLAY_NAME = os.environ.get("AGENT_ENGINE_DISPLAY_NAME", "forex-analysis-agent")  # Enterprise 側で見える表示名。案件名に合わせて置換。
DESCRIPTION = os.environ.get(
    "AGENT_ENGINE_DESCRIPTION",
    "ADK と MCP を使って JPY 対 USD・CNY・EUR の為替分析を行うデモエージェント。",
)  # 別案件では業務内容を説明する文章へ置換。

REGISTERED_OPERATIONS = {
    "": [
        "get_session",  # 基本的に維持。Gemini Enterprise からのセッション取得で使われる。
        "list_sessions",  # 基本的に維持。セッション一覧操作が必要なため残す。
        "create_session",  # 基本的に維持。Enterprise からの新規会話開始で使われる。
        "delete_session",  # 基本的に維持。不要なら外せるが、運用上は残す方が安全。
    ],
    "stream": [
        "stream_query",  # 直接ストリーミング確認に使う。別 ADK 構成でも通常は残す。
    ],
    "async_stream": [
        "streaming_agent_run_with_events",  # Gemini Enterprise 互換で重要。Enterprise を使うなら原則残す。
    ],
}


def deploy():
    """ADK エージェントを Agent Engine へデプロイする。"""
    vertexai.init(
        project=PROJECT_ID,
        location=LOCATION,
        staging_bucket=STAGING_BUCKET,
    )

    print("=== Agent Engine へデプロイ ===")
    print(f"Project:  {PROJECT_ID}")
    print(f"Location: {LOCATION}")
    print(f"Staging:  {STAGING_BUCKET}")
    print(f"Model:    {root_agent.model}")
    print()

    module_agent = ModuleAgent(
        module_name="root_agent",  # 公開エントリポイントのモジュール名。root_agent.py 以外へ変えるならここを置換。
        agent_name="agent_app",  # ModuleAgent が読む公開変数名。root_agent.py 側の変数名を変えたらここも置換。
        register_operations=REGISTERED_OPERATIONS,
        agent_framework=agent_app.agent_framework,  # ADK 利用時は通常このまま。独自ラッパーに変えるなら再検討。
    )

    remote_app = AgentEngine.create(
        agent_engine=module_agent,
        display_name=DISPLAY_NAME,
        description=DESCRIPTION,
        requirements=[
            "google-adk==1.27.4",  # ADK バージョンを上げるなら動作確認込みで置換。
            "google-cloud-aiplatform[agent_engines,adk]>=1.101.0",  # Vertex SDK。案件標準バージョンがあれば置換。
            "mcp[cli]>=1.0.0",  # MCP 依存。別構成でも通常は維持。
            "httpx",  # HTTP クライアント。不要なら削除、追加依存があればここへ追記。
            "python-dotenv>=1.0.0",  # .env 読み込み用。不要なら削除可能。
        ],
        extra_packages=[
            "forex_agent",  # ADK agent package。別案件では新しい agent package 名へ置換。
            "mcp_server",  # MCP server package。別案件では新しい MCP package 名へ置換。
            "installation_scripts/install_mcp.sh",  # セットアップスクリプト。別案件で依存追加があるなら置換。
            "root_agent.py",  # 公開エントリポイント。ファイル名を変えるなら置換。
        ],
        build_options={
            "installation": [
                "installation_scripts/install_mcp.sh",  # 追加セットアップ不要なら簡略化可。別案件の導入スクリプトへ置換してもよい。
            ],
        },
    )

    print()
    print("デプロイ完了")
    print(f"Resource Name: {remote_app.resource_name}")
    print(f"Display Name:  {remote_app.display_name}")
    return remote_app


if __name__ == "__main__":
    deploy()

