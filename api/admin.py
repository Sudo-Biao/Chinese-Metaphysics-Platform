"""Private administrator API used only by the backend-hosted operations console."""
from __future__ import annotations

import os
import platform
import time
from core.login_limiter import LoginFailureWindow
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from core import user_db
from api.route_inventory import http_routes
from models.common import ApiResponse


router = APIRouter(prefix="/admin", tags=["后台管理"])
_LOGIN_WINDOW_SECONDS = 15 * 60
_LOGIN_MAX_ATTEMPTS = 5
_login_attempts = LoginFailureWindow(_LOGIN_MAX_ATTEMPTS, _LOGIN_WINDOW_SECONDS)


class AdminLoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=30)
    password: str = Field(..., min_length=6, max_length=100)


class UserStatusRequest(BaseModel):
    is_active: bool


class UserRoleRequest(BaseModel):
    role: str = Field(..., pattern="^(user|admin)$")


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _check_login_rate(request: Request) -> None:
    key = _client_key(request)
    if _login_attempts.blocked(key):
        raise HTTPException(status_code=429, detail="登录失败次数过多，请稍后再试")


def _record_login_failure(request: Request) -> None:
    _login_attempts.record(_client_key(request))


def _require_admin(request: Request):
    token = request.headers.get("X-Admin-Token", "")
    if not token:
        raise HTTPException(status_code=401, detail="请先登录管理控制台")
    admin = user_db.get_admin_by_token(token)
    if not admin:
        raise HTTPException(status_code=403, detail="管理员会话无效或权限不足")
    return admin


@router.post("/auth/login", summary="管理员登录")
async def admin_login(req: AdminLoginRequest, request: Request):
    _check_login_rate(request)
    result = user_db.admin_login(req.username, req.password)
    if not result["success"]:
        _record_login_failure(request)
        raise HTTPException(status_code=401, detail=result["error"])
    _login_attempts.pop(_client_key(request), None)
    return ApiResponse(success=True, data=result["user"])


@router.get("/auth/me", summary="当前管理员")
async def admin_me(request: Request):
    return ApiResponse(success=True, data=_require_admin(request))


@router.post("/auth/logout", summary="管理员退出")
async def admin_logout(request: Request):
    _require_admin(request)
    token = request.headers.get("X-Admin-Token", "")
    user_db.revoke_token(token)
    return ApiResponse(success=True, data={"logged_out": True})


@router.get("/dashboard", summary="管理概览")
async def dashboard(request: Request):
    _require_admin(request)
    return ApiResponse(success=True, data=user_db.admin_dashboard())


@router.get("/users", summary="用户列表")
async def users(
    request: Request,
    search: str = Query("", max_length=60),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    _require_admin(request)
    return ApiResponse(success=True, data=user_db.admin_list_users(search, limit, offset))


@router.patch("/users/{user_id}/status", summary="启用或停用用户")
async def set_user_status(user_id: int, req: UserStatusRequest, request: Request):
    admin = _require_admin(request)
    try:
        data = user_db.admin_set_user_active(admin["id"], user_id, req.is_active)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ApiResponse(success=True, data=data)


@router.patch("/users/{user_id}/role", summary="修改用户角色")
async def set_user_role(user_id: int, req: UserRoleRequest, request: Request):
    admin = _require_admin(request)
    try:
        data = user_db.admin_set_user_role(admin["id"], user_id, req.role)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ApiResponse(success=True, data=data)


@router.post("/users/{user_id}/revoke-session", summary="撤销用户会话")
async def revoke_user_session(user_id: int, request: Request):
    admin = _require_admin(request)
    try:
        data = user_db.admin_revoke_user_session(admin["id"], user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ApiResponse(success=True, data=data)


@router.get("/audit", summary="操作审计")
async def audit(
    request: Request,
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    _require_admin(request)
    return ApiResponse(success=True, data=user_db.admin_list_audit(limit, offset))


@router.get("/system", summary="系统状态")
async def system_status(request: Request):
    _require_admin(request)
    root = Path(__file__).resolve().parents[1]
    knowledge_dir = root / "knowledge"
    knowledge_files = [p for p in knowledge_dir.rglob("*") if p.is_file() and p.suffix in {".py", ".json", ".md", ".txt"}]
    db_size = os.path.getsize(user_db.DB_PATH) if os.path.exists(user_db.DB_PATH) else 0
    data = {
        "service": "八卦推演 API",
        "version": request.app.version,
        "python": platform.python_version(),
        "route_count": sum(1 for _ in http_routes(request.app)),
        "database_bytes": db_size,
        "knowledge_files": len(knowledge_files),
        "knowledge_bytes": sum(p.stat().st_size for p in knowledge_files),
        "status": "online",
    }
    return ApiResponse(success=True, data=data)
