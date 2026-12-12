import asyncio

from app.push_delivery import configured, send_wake


def test_apns_is_explicitly_unavailable_until_transport_is_implemented():
    assert not configured("apns")
    result = asyncio.run(send_wake("apns", "synthetic-token", None, None, 60))
    assert result.state == "not_configured"
