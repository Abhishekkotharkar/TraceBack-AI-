from uuid import uuid4
import pytest
from app.protection_extensions import ManagedProtectionContext, ManagedProtectionRegistry


def test_consumer_and_unverified_devices_are_ineligible_for_system_controls():
    consumer = ManagedProtectionContext(uuid4(), 1, None, "android_enterprise", False, False)
    claimed = ManagedProtectionContext(uuid4(), 1, uuid4(), "android_enterprise", True, False)
    unsupported = ManagedProtectionContext(uuid4(), 1, uuid4(), "unknown", True, True)
    assert not consumer.eligible and not claimed.eligible and not unsupported.eligible


@pytest.mark.asyncio
async def test_no_manufacturer_or_enterprise_adapter_is_active_by_default():
    context = ManagedProtectionContext(uuid4(), 3, uuid4(), "android_enterprise", True, True)
    assert await ManagedProtectionRegistry().capabilities(context) is None
