"""デバッグ版 - シンプルなQueryable実装"""

from vertexai.preview.reasoning_engines import Queryable

class SimpleDebugQueryable(Queryable):
    """テスト用のシンプルQueryable"""
    
    async def query(self, user_input: str) -> str:
        """シンプルな応答を返す"""
        return f"Debug response: {user_input}"

# インスタンス生成
app = SimpleDebugQueryable()
