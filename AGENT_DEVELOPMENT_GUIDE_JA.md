# ADK + MCP + Gemini Enterprise 連携ガイド

## このプロジェクトの特徴

このプロジェクトは、単に ADK のエージェントを動かすためのサンプルではありません。  
目的は、顧客に対して次の流れを見せることです。

1. MCP サーバーで業務機能をツールとして公開する
2. ADK エージェントからその MCP ツールを呼ぶ
3. Vertex AI Agent Engine へデプロイする
4. Gemini Enterprise から利用可能な形で公開する

このサンプルの実装上の特徴は次の通りです。

- MCP サーバーは `mcp_server/server.py` に分離されている
- ADK エージェントは `forex_agent/agent.py` に分離されている
- Agent Engine 向け公開入口は `root_agent.py` に分離されている
- デプロイ設定は `deploy.py` に分離されている
- Gemini Enterprise 互換のために `streaming_agent_run_with_events` を公開している

この構造を保ったまま中身だけ差し替えれば、別業務向けエージェントにも流用できます。

## ファイルごとの役割

- `mcp_server/server.py`
  MCP サーバー本体です。外部 API、社内 API、DB、SaaS などへの接続処理をここへ実装します。
- `forex_agent/agent.py`
  ADK の `LlmAgent` 定義です。モデル、プロンプト、MCP 接続方法をここで定義します。
- `root_agent.py`
  Agent Engine が import する公開エントリポイントです。
- `deploy.py`
  Agent Engine へデプロイするスクリプトです。Enterprise 互換の公開メソッドもここで決まります。

## 既存 MCP がすでにある場合の差し替え手順

既存の MCP サーバーがすでにある場合は、ゼロから作る必要はありません。基本的には次の差し替えで済みます。

1. `forex_agent/agent.py` の接続先を変える
   - `MCP_SERVER_SCRIPT` が既存 MCP サーバーの実体を指すようにする
   - `PYTHON_CMD` を必要に応じて `python`、`uv`、`node` などへ変える
   - `StdioServerParameters(command=..., args=...)` を既存 MCP の起動方法へ合わせる

2. `AGENT_INSTRUCTION` を変える
   - 既存 MCP が公開しているツール名をそのままプロンプトへ明記する
   - 為替分析向けの説明は削除し、新しい業務用途へ置き換える

3. `deploy.py` の配布物を変える
   - `extra_packages` に既存 MCP のディレクトリやファイルを入れる
   - 既存 MCP が別 package 名なら `mcp_server` を置き換える

4. 依存関係を見直す
   - 既存 MCP が SDK や DB ドライバを必要とするなら `requirements` へ追加する
   - セットアップスクリプトが必要なら `installation_scripts/install_mcp.sh` を更新する

### 既存 MCP を差し替えるときの確認事項

- stdio 起動できるか
- ツール名が ADK 側のプロンプトと一致しているか
- デプロイ時に必要なファイルが `extra_packages` に含まれているか
- 認証情報が Agent Engine 側で参照できるか

## MCP がまだない場合にゼロから作る手順

MCP が存在しない場合は、まず「LLM に何をさせたいか」ではなく、「どんな業務操作をツール化するか」から逆算します。

### 手順

1. 業務ユースケースを整理する
   例:
   - 顧客情報を検索する
   - 案件の状態を確認する
   - 社内文書を検索する
   - 在庫や価格を確認する

2. ツールを細かく分解する
   良い例:
   - `search_customer`
   - `get_customer_detail`
   - `list_open_cases`

   悪い例:
   - `do_everything`

3. `mcp_server/server.py` をベースに `FastMCP` サーバーを書く
   - `mcp = FastMCP(...)`
   - `@mcp.tool()` でツール関数を定義
   - 各ツールは安定した JSON を返す

4. 外部接続処理を実装する
   - REST API
   - GraphQL
   - DB
   - 社内 SDK

5. `forex_agent/agent.py` 側でツール説明を合わせる
   - ツール名
   - 利用方針
   - 出力形式
   - 禁止事項

6. `deploy.py` で配布対象と依存を揃える

7. Agent Engine と Gemini Enterprise の両方で動作確認する

## どういう場合は「書けない」か

MCP サーバーや Gemini Enterprise 用エージェントは、何でも作れるわけではありません。次のようなケースは、そのままでは実装しにくい、または書けません。

### 1. 接続先システムに API や自動化手段がない

例:
- GUI でしか操作できない
- 非公開の専用クライアントでしか使えない
- 操作を完全に人手に依存している

この場合、MCP 以前に「外から呼べるインターフェース」が必要です。

### 2. 利用規約やセキュリティ上、機械実行が禁止されている

例:
- スクレイピング禁止
- サービスアカウント利用禁止
- API 経由の参照禁止

この場合は実装ではなく運用・契約の問題なので、コードだけでは解決できません。

### 3. 認証方式が Agent Engine 上で扱いにくい

例:
- 端末ローカルの GUI ログイン必須
- USB キー必須
- 人間の MFA 操作を毎回要求

こうした方式はサーバー上の常駐エージェントと相性が悪いです。

### 4. 返却データの構造が不安定すぎる

例:
- 同じ API なのに毎回キー名が変わる
- 失敗時レスポンスが一定しない
- HTML を無理やり解析するしかない

この場合、MCP ツール層で十分な正規化が必要です。正規化できないなら、LLM 利用に向きません。

### 5. リアルタイム制約が厳しすぎる

例:
- 数百ミリ秒未満で必ず応答しないといけない
- 長いツールチェーンが許されない

この場合は LLM エージェントより、専用 API や事前計算の方が適しています。

## 実装時の注意点

### ツールは小さく分ける

モデルに正しく選ばせるには、ツールの責務を分けた方がよいです。

### 返却形式を固定する

最低でも次のようなキーは安定させてください。

- `status`
- `error`
- `data`
- `date`

### プロンプトとツール名を一致させる

`AGENT_INSTRUCTION` に書いたツール名と、`@mcp.tool()` の関数名がずれると、そのまま壊れます。

### Agent Engine と Enterprise の両方で確認する

Agent Engine へ直接投げて成功しても、Gemini Enterprise 側では `streaming_agent_run_with_events` が必要です。  
この差を見落とすと、本番前に壊れます。

## このサンプルを別案件へ流用するときの最短手順

1. `mcp_server/server.py` を新しい業務ロジックへ置き換える
2. `forex_agent/agent.py` のプロンプトと MCP 接続先を置き換える
3. `root_agent.py` で公開する ADK agent を置き換える
4. `deploy.py` の表示名、説明、配布ファイル、依存関係を置き換える
5. デプロイする
6. Gemini Enterprise 側の resource name を新しいものへ更新する

## まとめ

このプロジェクトの本質は、為替ロジックそのものではなく、次の分離構造にあります。

- MCP サーバーで業務機能を外出しする
- ADK エージェントでそのツールを使わせる
- Agent Engine / Gemini Enterprise で使える公開形に整える

別の業務エージェントを作るときは、この構造を崩さず、中身だけを差し替えるのが最も安全です。

