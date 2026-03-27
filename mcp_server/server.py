"""Frankfurter API を使うサンプル MCP サーバー。"""

from __future__ import annotations

import json
import urllib.request
from datetime import date, timedelta

from mcp.server.fastmcp import FastMCP


mcp = FastMCP(
    "forex-jpy-server",  # MCP サーバーの表示名。別案件なら "crm-server" や "inventory-server" などへ置換。
    instructions="JPY を基準に USD・CNY・EUR の為替情報を返す。",  # MCP 全体の説明。別業務の責務説明へ置換。
)

BASE_URL = "https://api.frankfurter.dev"  # 接続先 API。既存 SaaS や社内 API を使うなら、そのベース URL へ置換。
TARGET_CURRENCIES = "USD,CNY,EUR"  # このサンプルで扱う通貨。別業務なら対象コードや固定パラメータへ置換。
SUPPORTED_CURRENCIES = {"USD", "CNY", "EUR"}  # 許可する入力値。別業務なら許可 ID、カテゴリ、操作種別へ置換。


def _fetch_json(url: str) -> dict:
    """外部 API から JSON を取得する共通処理。"""
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",  # 接続先 API が別形式なら適切な Content-Type / Accept へ置換。
            "User-Agent": "forex-mcp-agent/1.0",  # 顧客向け製品名や社内識別子が必要なら置換。
        },
    )
    with urllib.request.urlopen(req, timeout=15) as response:  # API が遅いなら timeout を延長。認証が必要ならここでヘッダー追加。
        return json.loads(response.read().decode("utf-8"))


@mcp.tool()
def get_jpy_latest_rates() -> dict:
    """最新レート取得ツール。"""
    url = f"{BASE_URL}/v1/latest?base=JPY&symbols={TARGET_CURRENCIES}"  # 接続先 API のエンドポイント仕様に合わせて URL を置換。
    data = _fetch_json(url)
    return {
        "status": "success",  # 返却形式は ADK 側で扱いやすいように安定させる。別 MCP でもキー構造はなるべく揃える。
        "date": data.get("date"),
        "base": data.get("base"),
        "amount": data.get("amount", 1),
        "rates": data.get("rates", {}),
        "description": "1 JPY あたりの最新レート。",  # 別業務なら "顧客概要" や "在庫一覧" など説明文へ置換。
    }


@mcp.tool()
def get_jpy_rate_history(days: int = 30) -> dict:
    """過去レート推移取得ツール。"""
    normalized_days = max(1, min(int(days), 365))  # 入力制約。別業務ならページサイズ上限や検索件数制限へ置換。
    end_date = date.today()
    start_date = end_date - timedelta(days=normalized_days)
    url = (
        f"{BASE_URL}/v1/{start_date.isoformat()}..{end_date.isoformat()}"  # 日付レンジ API を使う例。別 API ならクエリ構造を置換。
        f"?base=JPY&symbols={TARGET_CURRENCIES}"
    )
    data = _fetch_json(url)
    rates = data.get("rates", {})
    return {
        "status": "success",
        "base": data.get("base"),
        "start_date": data.get("start_date", start_date.isoformat()),
        "end_date": data.get("end_date", end_date.isoformat()),
        "data_points": len(rates),
        "rates": rates,  # 別業務なら履歴配列、ログ一覧、イベント時系列などへ置換。
    }


@mcp.tool()
def convert_jpy(target_currency: str, amount: float = 1_000_000) -> dict:
    """日本円を対象通貨へ換算するツール。"""
    target = target_currency.upper().strip()  # 入力整形。別業務なら顧客 ID 正規化や商品コード整形へ置換。
    if target not in SUPPORTED_CURRENCIES:  # 入力バリデーション。別業務でも許可対象チェックを入れる。
        return {
            "status": "error",
            "error": f"未対応の通貨です: {target}。USD / CNY / EUR を指定してください。",  # 別業務なら対象外 ID や権限エラー文言へ置換。
        }

    normalized_amount = float(amount)
    url = (
        f"{BASE_URL}/v1/latest?base=JPY&symbols={target}"  # 別業務なら見積 API、検索 API、計算 API などの URL へ置換。
        f"&amount={normalized_amount}"
    )
    data = _fetch_json(url)
    converted_amount = data.get("rates", {}).get(target)
    unit_rate = (
        converted_amount / normalized_amount
        if converted_amount is not None and normalized_amount
        else None
    )
    return {
        "status": "success",
        "from": "JPY",  # 別業務なら "source_system" や "customer_id" など適切なキーへ置換。
        "to": target,  # 別業務なら "target_system" や "product_code" などへ置換。
        "amount_jpy": normalized_amount,  # 別業務なら元入力値のキー名へ置換。
        "converted_amount": converted_amount,  # 別業務なら計算結果や参照結果へ置換。
        "rate": unit_rate,  # 別業務で単価やスコアがなければ削除してよい。
        "date": data.get("date"),
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")  # ADK の MCPToolset を使う限り stdio のまま。HTTP や SSE に変えるなら agent.py 側も一緒に置換。

