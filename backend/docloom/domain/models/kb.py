"""
知识库表
"""
from datetime import datetime

from docloom.domain.datetime_utils import utc_now
from docloom.domain.models.user import _uuid

from sqlmodel import Field, SQLModel


class KnowledgeBase(SQLModel, table=True):
    id: str = Field(default_factory=_uuid, primary_key=True)
    name: str = Field(default="")
    description: str = Field(default="")
    owner_user_id: str = Field(index=True)
    # 检索距离阈值（L2，越小越相似）：为空时沿用全局 RETRIEVAL_MAX_DISTANCE
    retrieval_max_distance: float | None = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
