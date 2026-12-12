from .schemas import LocationReport

def location_signature_payload(body: LocationReport) -> bytes:
    """Canonical payload signed by the active installation key."""
    fields = [
        str(body.installation_id), str(body.ownership_epoch),
        format(body.latitude, ".7f"), format(body.longitude, ".7f"),
        format(body.accuracy_m, ".2f"), body.observed_at.isoformat(),
        str(body.battery_percent), str(body.charging), body.network_type,
    ]
    if body.event_id is not None:
        fields.append(str(body.event_id))
    return "|".join(fields).encode("utf-8")
