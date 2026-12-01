"""
当前用户
"""
from fastapi import APIRouter, Request, Depends

from docloom.api.deps import get_current_user
from docloom.api.response import success
from docloom.api.schemas.auth import UserPublic
from docloom.domain.models.user import User

router = APIRouter()


@router.get("/users/me")
def api_me(request: Request, current_user: User = Depends(get_current_user)):
    data = UserPublic(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
    ).model_dump()
    return success(data=data, request_id=request.state.request_id)
