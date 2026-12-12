"""Aggregate account counts for an authenticated, MFA-verified administrator."""
from fastapi import Depends, Request, Response
from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import ApiAuditLog, User, UserRole, UserSession
from .security import db_dependency, rate_limit, require_role


async def is_administrator(db: AsyncSession, user_id) -> bool:
    role = await db.scalar(select(UserRole.id).where(UserRole.user_id == user_id, UserRole.role == "admin"))
    return role is not None


def mount_admin_overview(app, require_fresh_mfa):
    @app.get("/api/v1/admin/overview")
    async def overview(request: Request, response: Response, actor=Depends(require_role("admin")),
                       db: AsyncSession = Depends(db_dependency)):
        require_fresh_mfa(request)
        await rate_limit(request, "admin_overview", account=str(actor[0].id), limit=60, window=3600)
        active = select(func.count(distinct(UserSession.user_id))).join(User, User.id == UserSession.user_id).where(
            User.status == "active", UserSession.revoked_at.is_(None), UserSession.expires_at > func.now())
        accounts = select(func.count()).select_from(User)
        total, signed_in = (await db.execute(select(accounts.scalar_subquery(), active.scalar_subquery()))).one()
        db.add(ApiAuditLog(request_id=request.state.request_id, action="admin.overview_read", actor_id=actor[0].id))
        response.headers["Cache-Control"] = "no-store"
        return {"registered_accounts": total, "accounts_with_valid_sessions": signed_in}
