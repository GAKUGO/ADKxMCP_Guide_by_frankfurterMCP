"""Smoke test for the deployed Vertex AI Agent Engine forex agent."""

from __future__ import annotations

import os
import sys

import vertexai
from dotenv import load_dotenv
from vertexai import agent_engines


load_dotenv()

PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "dsk-agentspace-trial")
LOCATION = os.environ.get("GCP_LOCATION", "us-central1")
RESOURCE_NAME = os.environ.get(
    "AGENT_ENGINE_RESOURCE_NAME",
    "projects/886325466422/locations/us-central1/reasoningEngines/3187528739143548928",
)
PROMPT = (
    "请给我最新的JPY兑USD、CNY、EUR汇率，并简要分析趋势和换汇影响。"
)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    vertexai.init(project=PROJECT_ID, location=LOCATION)
    agent = agent_engines.get(RESOURCE_NAME)
    session = agent.create_session(user_id="test_user")
    session_id = session.get("id") or session.get("session_id")
    print(f"Session: {session_id}")
    print(f">>> {PROMPT}")
    print("--- Agent Response ---")
    for event in agent.stream_query(
        user_id="test_user",
        session_id=session_id,
        message=PROMPT,
    ):
        print(event)


if __name__ == "__main__":
    main()
