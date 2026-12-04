"""
api/auth.py
===========
User authentication and saved charts API.
"""
from core.login_limiter import LoginFailureWindow

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Optional, List
from models.common import ApiResponse, ContractRouter

router = ContractRouter(prefix="/user", tags=["用户系统"])

_LOGIN_WINDOW_SECONDS = 15 * 60
_LOGIN_MAX_ATTEMPTS = 5
_login_attempts = LoginFailureWindow(_LOGIN_MAX_ATTEMPTS, _LOGIN_WINDOW_SECONDS)
# Also limit one client trying many usernames; do not trust arbitrary forwarded
# headers. A successful account login does not reset this aggregate window.
_host_login_attempts = LoginFailureWindow(30, _LOGIN_WINDOW_SECONDS)


def _login_key(request: Request, username: str) -> str:
    host = request.client.host if request.client else "unknown"
    return f"{host}:{username.strip().lower()}"


def _check_login_rate(request: Request, username: str) -> None:
    host = request.client.host if request.client else "unknown"
    if _login_attempts.blocked(_login_key(request, username)) or _host_login_attempts.blocked(host):
        raise HTTPException(status_code=429, detail="登录失败次数过多，请稍后再试")


def _record_login_failure(request: Request, username: str) -> None:
    _login_attempts.record(_login_key(request, username))
    _host_login_attempts.record(request.client.host if request.client else "unknown")


def _clear_login_failures(request: Request, username: str) -> None:
    _login_attempts.pop(_login_key(request, username), None)

class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(..., min_length=2, max_length=30)
    password: str = Field(..., min_length=6, max_length=100)
    display_name: Optional[str] = Field(None, max_length=50)

class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(..., min_length=2, max_length=30)
    password: str = Field(..., min_length=1, max_length=100)

class SaveChartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    module: str = Field("bazi", pattern="^(bazi|ziwei|liuyao|qimen|fengshui|xuankong|yangzhai|date|knowledge)$")
    title: str = Field("", max_length=200)
    summary: str = Field("", max_length=5000)
    birth_info: dict = Field(default_factory=dict)
    chart_data: dict = Field(default_factory=dict)
    notes: str = Field("", max_length=20000)
    tags: str = Field("", max_length=500)

class UpdateNotesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    notes: str = Field("", max_length=20000)

def _get_user(request: Request):
    """Extract user from X-User-Token header."""
    from core.user_db import get_user_by_token
    token = request.headers.get("X-User-Token", "")
    if not token:
        return None
    return get_user_by_token(token)

def _require_user(request: Request):
    user = _get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="请先登录")
    return user

# ── Auth endpoints ──

@router.post("/register", summary="注册")
async def user_register(req: RegisterRequest):
    from core.user_db import register
    result = register(req.username, req.password, req.display_name)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return ApiResponse(success=True, data=result["user"])

@router.post("/login", summary="登录")
async def user_login(req: LoginRequest, request: Request):
    from core.user_db import login
    _check_login_rate(request, req.username)
    result = login(req.username, req.password)
    if not result["success"]:
        _record_login_failure(request, req.username)
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    _clear_login_failures(request, req.username)
    return ApiResponse(success=True, data=result["user"])

@router.get("/me", summary="当前用户信息")
async def user_me(request: Request):
    user = _require_user(request)
    return ApiResponse(success=True, data=user)

@router.post("/logout", summary="注销当前登录")
async def user_logout(request: Request):
    token = request.headers.get("X-User-Token", "")
    if not token:
        raise HTTPException(status_code=401, detail="请先登录")
    from core.user_db import revoke_token
    revoke_token(token)
    return ApiResponse(success=True, data={"logged_out": True})

# ── Saved charts endpoints ──

@router.post("/charts", summary="保存命盘")
async def save_user_chart(req: SaveChartRequest, request: Request):
    user = _require_user(request)
    from core.user_db import save_chart
    result = save_chart(user["id"], req.module, req.title, req.summary,
                        req.birth_info, req.chart_data, req.notes, req.tags)
    return ApiResponse(success=True, data=result)

@router.get("/charts", summary="我的命盘列表")
async def list_user_charts(request: Request, module: Optional[str] = None,
                           limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    user = _require_user(request)
    from core.user_db import list_charts
    charts = list_charts(user["id"], module, limit=limit, offset=offset)
    return ApiResponse(success=True, data=charts)

@router.get("/charts/{chart_id}", summary="命盘详情")
async def get_user_chart(chart_id: int, request: Request):
    user = _require_user(request)
    from core.user_db import get_chart
    chart = get_chart(user["id"], chart_id)
    if not chart:
        raise HTTPException(status_code=404, detail="命盘不存在")
    return ApiResponse(success=True, data=chart)

@router.put("/charts/{chart_id}/notes", summary="更新断事笔记")
async def update_chart_notes(chart_id: int, req: UpdateNotesRequest, request: Request):
    user = _require_user(request)
    from core.user_db import update_notes
    ok = update_notes(user["id"], chart_id, req.notes)
    if not ok:
        raise HTTPException(status_code=404, detail="命盘不存在")
    return ApiResponse(success=True, data={"updated": True})

@router.delete("/charts/{chart_id}", summary="删除命盘")
async def delete_user_chart(chart_id: int, request: Request):
    user = _require_user(request)
    from core.user_db import delete_chart
    ok = delete_chart(user["id"], chart_id)
    if not ok:
        raise HTTPException(status_code=404, detail="命盘不存在")
    return ApiResponse(success=True, data={"deleted": ok})

# ── Birth info endpoints ──

class BirthInfoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    year: int = Field(1990, ge=1800, le=2200)
    month: int = Field(5, ge=1, le=12)
    day: int = Field(22, ge=1, le=31)
    hour: int = Field(8, ge=0, le=23)
    minute: int = Field(0, ge=0, le=59)
    gender: str = Field("male", pattern="^(male|female)$")
    is_lunar: bool = True
    is_leap_month: bool = False
    province: Optional[str] = Field(None, max_length=100)
    city: Optional[str] = Field(None, max_length=100)

    @model_validator(mode="after")
    def validate_birth_datetime(self):
        if self.is_leap_month and not self.is_lunar:
            raise ValueError("公历日期不能设置闰月")
        try:
            if self.is_lunar:
                from lunar_python import Lunar
                lunar_month = -self.month if self.is_leap_month else self.month
                Lunar.fromYmdHms(self.year, lunar_month, self.day, self.hour, self.minute, 0)
            else:
                from datetime import datetime
                datetime(self.year, self.month, self.day, self.hour, self.minute)
        except Exception as exc:
            raise ValueError("请输入真实存在的出生日期时间") from exc
        return self

@router.get("/birth-info", summary="获取保存的生辰信息")
async def get_birth_info(request: Request):
    user = _require_user(request)
    from core.user_db import get_birth_info
    info = get_birth_info(user["id"])
    return ApiResponse(success=True, data=info)

@router.post("/birth-info", summary="保存生辰信息")
async def save_birth_info(req: BirthInfoRequest, request: Request):
    user = _require_user(request)
    from core.user_db import save_birth_info
    payload = req.model_dump()
    ok = save_birth_info(user["id"], payload)
    if not ok:
        raise HTTPException(status_code=400, detail="保存失败")
    return ApiResponse(success=True, data=payload)
