from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import get_settings
from ..crud import get_or_create_mock_user
from ..db import get_db
from ..schemas import AuthLoginSchema, AuthResponseSchema, UserSummarySchema

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.get("/wechat/url")
def get_wechat_auth_url() -> dict:
    settings = get_settings()
    url = (
        "https://open.weixin.qq.com/connect/oauth2/authorize"
        f"?appid={settings.wechat_app_id}"
        f"&redirect_uri={settings.wechat_redirect_uri}"
        "&response_type=code&scope=snsapi_userinfo&state=weilian#wechat_redirect"
    )
    return {"url": url}


@router.post("/mock-login", response_model=AuthResponseSchema)
def mock_login(payload: AuthLoginSchema, db: Session = Depends(get_db)) -> AuthResponseSchema:
    if not payload.token:
        raise HTTPException(status_code=400, detail="token 不能为空")
    user = get_or_create_mock_user(db, "张三")
    return AuthResponseSchema(
        user=UserSummarySchema.model_validate(user),
        session_token=f"mock-session-{payload.token}",
    )


@router.get("/me", response_model=UserSummarySchema)
def get_current_user(db: Session = Depends(get_db)) -> UserSummarySchema:
    user = get_or_create_mock_user(db, "李四")
    return UserSummarySchema.model_validate(user)
