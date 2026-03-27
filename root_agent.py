"""Agent Engine が import する公開エントリポイント。"""

from vertexai.agent_engines import AdkApp

from forex_agent.agent import root_agent


agent_app = AdkApp(agent=root_agent)  # 別の ADK agent を公開する場合は root_agent を新しい agent 変数へ置換。

