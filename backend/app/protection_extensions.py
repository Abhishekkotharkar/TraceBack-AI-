"""Extension boundary for explicitly enrolled organization-managed devices.

This module defines no active vendor integration. Consumers and API routes must
never infer operating-system protection from an installed TraceBack app.
"""
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


SUPPORTED_MANAGEMENT_MODES = frozenset({
    "android_enterprise",
    "android_zero_touch",
    "android_management_api",
    "samsung_knox",
    "apple_automated_device_enrollment",
})


@dataclass(frozen=True)
class ManagedProtectionContext:
    device_id: UUID
    ownership_epoch: int
    tenant_id: UUID | None
    management_mode: str
    organization_owned: bool
    enrollment_verified: bool

    @property
    def eligible(self) -> bool:
        return bool(
            self.tenant_id
            and self.organization_owned
            and self.enrollment_verified
            and self.ownership_epoch > 0
            and self.management_mode in SUPPORTED_MANAGEMENT_MODES
        )


@dataclass(frozen=True)
class ManagedProtectionCapabilities:
    provider: str
    checked_at: str
    managed_lost_mode: bool = False
    restore_during_setup: bool = False
    enforce_policy: bool = False
    prevent_shutdown: bool = False
    prevent_factory_reset: bool = False
    evidence_reference: str | None = None


class ManagedProtectionAdapter(Protocol):
    """Provider adapter must validate tenant/device/enrollment on each call."""

    async def get_capabilities(self, context: ManagedProtectionContext) -> ManagedProtectionCapabilities: ...


class ManagedProtectionRegistry:
    """Empty by default; no provider credentials or integration are shipped."""

    def __init__(self, adapters: dict[str, ManagedProtectionAdapter] | None = None):
        self._adapters = dict(adapters or {})

    def register(self, management_mode: str, adapter: ManagedProtectionAdapter) -> None:
        if management_mode not in SUPPORTED_MANAGEMENT_MODES:
            raise ValueError("Unsupported managed protection mode")
        self._adapters[management_mode] = adapter

    async def capabilities(self, context: ManagedProtectionContext) -> ManagedProtectionCapabilities | None:
        if not context.eligible:
            return None
        adapter = self._adapters.get(context.management_mode)
        if adapter is None:
            return None
        return await adapter.get_capabilities(context)
