"""Grant the single admin seat to an explicitly identified existing owner."""
import argparse
import asyncio
from uuid import UUID, uuid4

from sqlalchemy import select, text, update, func
from .db import SessionLocal
from .models import ApiAuditLog, MfaFactor, User, UserCredential, UserRole, UserSession


async def provision(user_id: UUID):
    async with SessionLocal.begin() as db:
        await db.execute(text("LOCK TABLE user_roles IN SHARE ROW EXCLUSIVE MODE"))
        if not await db.scalar(text("SELECT to_regclass('uq_single_administrator') IS NOT NULL")):
            raise ValueError("Apply the single-administrator index first.")
        current = (await db.scalars(select(UserRole.user_id).where(UserRole.role == "admin"))).one_or_none()
        if current == user_id:
            return
        if current is not None:
            raise ValueError("The administrator seat is occupied.")
        verified = await db.scalar(select(User.id).where(
            User.id == user_id, User.status == "active",
            select(UserCredential.id).where(UserCredential.user_id == User.id,
                UserCredential.kind == "phone", UserCredential.verified_at.is_not(None)).exists(),
            select(MfaFactor.id).where(MfaFactor.user_id == User.id,
                MfaFactor.confirmed_at.is_not(None)).exists(),
        ).with_for_update())
        if verified is None:
            raise ValueError("Select an active phone-verified owner with a confirmed authenticator.")
        db.add(UserRole(user_id=user_id, role="admin"))
        await db.execute(update(UserSession).where(UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None)).values(revoked_at=func.now()))
        db.add(ApiAuditLog(request_id=str(uuid4()), action="admin.provisioned_by_operator", actor_id=user_id))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("user_id", type=UUID)
    try:
        asyncio.run(provision(parser.parse_args().user_id))
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
