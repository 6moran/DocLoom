"""知识库级检索阈值：配置覆盖、缓存键隔离与库级统计接口。"""
from __future__ import annotations


# ── 阈值解析 ──

def test_retrieval_max_distance_falls_back_to_global(monkeypatch):
    import docloom.settings as settings_mod
    from docloom.usecases.chat_service import retrieval_max_distance

    monkeypatch.setattr(settings_mod.settings, "RETRIEVAL_MAX_DISTANCE", 1.2)
    assert retrieval_max_distance(None) == 1.2


def test_retrieval_max_distance_prefers_kb_override(monkeypatch):
    import docloom.settings as settings_mod
    from docloom.usecases.chat_service import retrieval_max_distance

    monkeypatch.setattr(settings_mod.settings, "RETRIEVAL_MAX_DISTANCE", 1.2)
    assert retrieval_max_distance(0.8) == 0.8


def test_retrieval_max_distance_zero_means_no_filter():
    from docloom.usecases.chat_service import retrieval_max_distance

    assert retrieval_max_distance(0) is None


# ── 检索过滤与缓存键 ──

class _FakeDoc:
    def __init__(self, cid: str):
        self.page_content = "x"
        self.metadata = {"chunk_id": cid}


def test_filter_uses_explicit_kb_threshold(monkeypatch):
    import docloom.settings as settings_mod
    from docloom.usecases.chat_service import _filter_scored_pairs

    # 全局阈值宽松，但本次检索按库配置收紧
    monkeypatch.setattr(settings_mod.settings, "RETRIEVAL_MAX_DISTANCE", 2.0)
    pairs = [(_FakeDoc("a"), 0.9), (_FakeDoc("b"), 1.5)]

    out = _filter_scored_pairs(pairs, 1.0)
    assert [c.metadata["chunk_id"] for c, _ in out] == ["a"]


def test_filter_explicit_none_disables_global_threshold(monkeypatch):
    import docloom.settings as settings_mod
    from docloom.usecases.chat_service import _filter_scored_pairs

    monkeypatch.setattr(settings_mod.settings, "RETRIEVAL_MAX_DISTANCE", 0.3)
    pairs = [(_FakeDoc("a"), 0.9)]
    assert len(_filter_scored_pairs(pairs, None)) == 1


def test_retrieval_cache_key_separates_thresholds():
    from docloom.usecases.chat_service import _retrieval_cache_key

    base = dict(
        kb_id="kb1",
        artifact_id="art1",
        search_k=5,
        question_norm="问题",
        scope_token="kb:kb1",
    )
    k_tight = _retrieval_cache_key(**base, max_distance=0.8)
    k_loose = _retrieval_cache_key(**base, max_distance=1.0)
    k_none = _retrieval_cache_key(**base, max_distance=None)

    assert k_tight != k_loose != k_none
    assert k_tight != k_none


# ── 接口：阈值配置持久化 + 库级统计 ──

def _create_kb(auth_client, name: str = "kb-threshold") -> str:
    r = auth_client.post("/api/v1/knowledge-bases", json={"name": name})
    assert r.status_code == 200
    return r.json()["data"]["id"]


def test_patch_kb_sets_retrieval_max_distance(auth_client):
    kb_id = _create_kb(auth_client)

    r = auth_client.patch(
        f"/api/v1/knowledge-bases/{kb_id}", json={"retrieval_max_distance": 0.85}
    )
    assert r.status_code == 200
    assert r.json()["data"]["retrieval_max_distance"] == 0.85

    r2 = auth_client.get(f"/api/v1/knowledge-bases/{kb_id}")
    assert r2.json()["data"]["retrieval_max_distance"] == 0.85


def test_patch_kb_zero_clears_override(auth_client):
    kb_id = _create_kb(auth_client, "kb-clear")
    auth_client.patch(
        f"/api/v1/knowledge-bases/{kb_id}", json={"retrieval_max_distance": 0.9}
    )

    r = auth_client.patch(
        f"/api/v1/knowledge-bases/{kb_id}", json={"retrieval_max_distance": 0}
    )
    assert r.status_code == 200
    assert r.json()["data"]["retrieval_max_distance"] is None


def test_patch_kb_rejects_negative_distance(auth_client):
    kb_id = _create_kb(auth_client, "kb-negative")
    r = auth_client.patch(
        f"/api/v1/knowledge-bases/{kb_id}", json={"retrieval_max_distance": -1}
    )
    # 统一响应体把请求校验失败收敛为 400，与其它接口保持一致
    assert r.status_code == 400


def test_kb_stats_empty_kb(auth_client):
    kb_id = _create_kb(auth_client, "kb-stats")

    r = auth_client.get(f"/api/v1/knowledge-bases/{kb_id}/stats")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["document_count"] == 0
    assert data["chunk_count"] == 0
    assert data["index_ready"] is False
    assert data["index_version"] is None


def test_kb_stats_requires_ownership(auth_client):
    r = auth_client.get("/api/v1/knowledge-bases/not-exist/stats")
    assert r.status_code == 404
