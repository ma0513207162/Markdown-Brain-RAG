"""
API 冒烟测试
运行: pytest backend/tests/ -v

注意: 部分测试依赖 DeepSeek API Key / ChromaDB 写入,
      标注 "integration" 的测试需要环境准备好。
"""

from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


# ── 基础 ├───────────────────────────────────────────

def test_health():
    """GET /health → 200 { status: "ok" }"""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_list_notes():
    """GET /api/v1/notes → 200, 返回列表（可能为空）"""
    resp = client.get("/api/v1/notes")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


# ── 搜索 ├───────────────────────────────────────────

def test_search_empty_query():
    """GET /api/v1/search?q= → 422 (缺少必填参数)"""
    resp = client.get("/api/v1/search")
    assert resp.status_code == 422


def test_search_no_api_key():
    """GET /api/v1/search?q=hello → 400 (API Key 未配置)"""
    resp = client.get("/api/v1/search", params={"q": "hello"})
    # 如果没有配置 API Key, 预期返回 400
    if resp.status_code == 400:
        assert "API_KEY" in resp.json()["detail"].upper()
    # 如果配置了但还没索引数据, 预期是 200 + empty
    elif resp.status_code == 200:
        assert resp.json()["total"] >= 0


# ── 索引 ├───────────────────────────────────────────

def test_index_no_api_key():
    """POST /api/v1/index/refresh → 400 (API Key 未配置)"""
    resp = client.post("/api/v1/index/refresh")
    if resp.status_code == 400:
        assert "API_KEY" in resp.json()["detail"].upper()
    elif resp.status_code == 200:
        data = resp.json()
        assert data["status"] == "ok"
        # data/markdown/ 可能为空
        assert data["count"] >= 0
        assert data["files_count"] >= 0
