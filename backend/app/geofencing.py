"""Consent-gated, uncertainty-aware safe-zone evaluation for accepted reports."""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .models import ApiAuditLog, GeofenceAlert, Location, Notification, SafeZone

MAX_GEOFENCE_ACCURACY_M = 200.0


def classify_geofence(distance_m: float, accuracy_m: float, radius_m: float) -> str | None:
    """Return inside/outside only when the reported uncertainty is decisive."""
    if distance_m < 0 or accuracy_m < 0 or radius_m <= 0:
        return None
    if distance_m + accuracy_m <= radius_m:
        return "inside"
    if distance_m - accuracy_m > radius_m:
        return "outside"
    return None


async def evaluate_location_for_zones(
    db: AsyncSession,
    *,
    location_id: UUID,
    device_id: UUID,
    owner_id: UUID,
    ownership_epoch: int,
    observed_at: datetime,
    accuracy_m: float,
    request_id: str,
    now: datetime | None = None,
) -> int:
    """Update each enabled zone once and persist transitions atomically.

    Called only for a newly inserted, signature-verified report after the API
    has locked and checked owner, epoch, account consent and installation
    permission. Poorly accurate reports move the monotonic watermark but do
    not change inside/outside state or emit an alert.
    """
    now = now or datetime.now(timezone.utc)
    if observed_at.tzinfo is None:
        observed_at = observed_at.replace(tzinfo=timezone.utc)
    # Reports that are stale or implausibly future-dated must not drive alerts.
    age = (now - observed_at).total_seconds()
    if age > settings.location_stale_after_seconds or age < -30:
        return 0

    zones = list((await db.scalars(
        select(SafeZone)
        .where(
            SafeZone.device_id == device_id,
            SafeZone.owner_id == owner_id,
            SafeZone.ownership_epoch == ownership_epoch,
            SafeZone.enabled.is_(True),
        )
        .order_by(SafeZone.id)
        .with_for_update()
    )).all())
    created = 0
    for zone in zones:
        if zone.last_observed_at and observed_at <= zone.last_observed_at:
            continue
        zone.last_observed_at = observed_at
        if accuracy_m > MAX_GEOFENCE_ACCURACY_M:
            continue
        distance_m = await db.scalar(
            select(func.ST_Distance(SafeZone.center, Location.point))
            .select_from(SafeZone)
            .join(Location, Location.id == location_id)
            .where(SafeZone.id == zone.id)
        )
        if distance_m is None:
            continue
        state = classify_geofence(float(distance_m), accuracy_m, zone.radius_m)
        # A fix whose uncertainty crosses the radius leaves state unchanged.
        if state is None:
            continue
        previous = zone.last_state
        zone.last_state = state
        if previous == "unknown" or previous == state:
            continue

        transition = "entry" if state == "inside" else "exit"
        alert = GeofenceAlert(
            zone_id=zone.id,
            device_id=device_id,
            owner_id=owner_id,
            ownership_epoch=ownership_epoch,
            location_id=location_id,
            transition=transition,
            distance_m=float(distance_m),
            accuracy_m=accuracy_m,
            observed_at=observed_at,
        )
        db.add(alert)
        await db.flush()
        if (transition == "entry" and zone.notify_entry) or (transition == "exit" and zone.notify_exit):
            # Durable in-app notification row shares the transaction and is
            # uniquely tied to the alert. Push delivery is not implied.
            db.add(Notification(user_id=owner_id, kind=f"geofence_{transition}", source_event_id=alert.id))
        db.add(ApiAuditLog(
            request_id=request_id,
            action=f"geofence.{transition}",
            actor_id=owner_id,
        ))
        created += 1
    await db.flush()
    return created
