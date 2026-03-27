"""ADK から MCP サーバーを呼び出すエージェント定義。"""

from __future__ import annotations

import os
import platform
import sys

from google.adk.agents.llm_agent import LlmAgent
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
from mcp import StdioServerParameters


def _resolve_mcp_server_script() -> str:
    """ローカル実行と Agent Engine 配布の両方で MCP サーバー本体を見つける。"""
    package_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(package_dir)
    candidates = [
        os.path.join(repo_root, "mcp_server", "server.py"),  # このサンプルの標準配置。別の MCP を使うなら新しい server.py の位置へ置換。
        os.path.join(package_dir, "..", "mcp_server", "server.py"),  # 相対配置で配布された場合の予備候補。構成を変えたらここも合わせて修正。
        os.path.join(repo_root, "server.py"),  # ルート直下へ置く簡易構成の予備候補。採用しないなら削除してよい。
    ]
    for path in candidates:
        normalized = os.path.abspath(path)
        if os.path.exists(normalized):
            return normalized
    for path_entry in sys.path:
        candidate = os.path.join(path_entry, "mcp_server", "server.py")  # site-packages へ同梱された MCP を探す。配布方法が違うなら探索先を置換。
        if os.path.exists(candidate):
            return candidate
    raise FileNotFoundError("mcp_server/server.py が見つかりません。接続先 MCP の配置を確認してください。")


MCP_SERVER_SCRIPT = _resolve_mcp_server_script()  # 別の MCP に差し替えるときは、最終的にここが新しい server.py を指すようにする。
PYTHON_CMD = "python" if platform.system() == "Windows" else "python3"  # Python 以外の実装なら "uv" / "node" / 実行バイナリへ置換。

# この指示文は「モデルにどのツールをどう使わせるか」を定義する。
# 別業務エージェントへ流用する場合は、業務内容、利用ツール名、出力方針を新用途向けに全面的に置き換える。
AGENT_INSTRUCTION = """あなたは外国為替分析アシスタントです。
日本円（JPY）を基準に、米ドル（USD）、人民元（CNY）、ユーロ（EUR）の為替分析を行ってください。

利用できるツール:
- get_jpy_latest_rates: 最新の JPY 為替レートを取得する
- get_jpy_rate_history: 過去一定期間の JPY 為替推移を取得する
- convert_jpy: 指定した日本円金額を対象通貨へ換算する

回答方針:
1. 為替レートや推移は必ずツールで取得した実データに基づいて説明すること。
2. 回答では現在のレート、最近のトレンド、実務上の示唆を明確に整理すること。
3. 少なくとも次の観点を含めること。
- 現在の為替水準
- 直近の変動傾向
- 両替や資金移動への影響
4. 特別な指定がない限り、日本語で簡潔かつ実用的に答えること。
"""


root_agent = LlmAgent(
    model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),  # モデルを変えるならここを置換。例: "gemini-2.5-pro"。
    name="forex_analysis_agent",  # Agent Engine 上の論理名。別案件では用途が分かる名前へ置換。
    description="MCP ツールを使って JPY 対 USD・CNY・EUR の為替分析を行うエージェント。",  # 別用途なら業務説明に置換。
    instruction=AGENT_INSTRUCTION,
    tools=[
        MCPToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command=PYTHON_CMD,  # 既存 MCP が Python 以外なら "node" や "uv" などへ置換。
                    args=[MCP_SERVER_SCRIPT],  # 既存 MCP の起動引数に置換。Node 製なら ["path/to/server.js"] など。
                ),
                timeout=30,  # 応答が遅い MCP をつなぐなら必要に応じて延長。
            ),
        ),
    ],
)

