"""
知识库相关 Pydantic DTO（请求/响应）

只做 HTTP 层数据校验与序列化，不含 ORM 模型。
"""
from datetime import datetime
from pydantic import BaseModel, Field


# ── 请求模型 ──

class KbCreateRequest(BaseModel):
    name: str
    description: str = ""

class KbUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    # 传 0 表示取消本库覆盖，回落到全局 RETRIEVAL_MAX_DISTANCE
    retrieval_max_distance: float | None = Field(default=None, ge=0)


# ── 响应模型 ──

class KbData(BaseModel):
    id: str
    name: str
    description: str
    owner_user_id: str
    retrieval_max_distance: float | None = None
    created_at: datetime
    updated_at: datetime


class KbListData(BaseModel):
    items: list[KbData]
    page: int
    page_size: int
    total: int


class KbStatsData(BaseModel):
    kb_id: str
    document_count: int
    chunk_count: int
    index_version: int | None = None
    index_ready: bool = False
    retrieval_max_distance: float | None = None
