package ai.traceback.android.core.location

import org.junit.Assert.assertEquals
import org.junit.Test

class SignedLocationReportTest {
    @Test fun canonicalPayloadMatchesBackendFieldOrderAndFormatting() {
        val payload = SignedLocationReport.canonicalPayload(
            "install-123", 4, 18.5204300, 73.8567430, 12.5,
            "2026-12-03T10:11:12.123000+00:00", 42, true, "wifi"
        ).toString(Charsets.UTF_8)

        assertEquals("install-123|4|18.5204300|73.8567430|12.50|2026-12-03T10:11:12.123000+00:00|42|True|wifi", payload)
    }

    @Test fun eventIdIsCoveredByInstallationSignatureForStableRetryIdentity() {
        val payload = SignedLocationReport.canonicalPayload(
            "install-123", 4, 18.5204300, 73.8567430, 12.5,
            "2026-12-03T10:11:12.123000+00:00", 42, true, "wifi", "e2f9b1c4-44a9-4a77-8b31-b1fd26f056e1"
        ).toString(Charsets.UTF_8)

        assertEquals("install-123|4|18.5204300|73.8567430|12.50|2026-12-03T10:11:12.123000+00:00|42|True|wifi|e2f9b1c4-44a9-4a77-8b31-b1fd26f056e1", payload)
    }

    @Test fun serverTimestampUsesIsoOffsetAndMicrosecondPrecision() {
        assertEquals("1970-01-01T00:00:00.123000+00:00", SignedLocationReport.serverTimestamp(123))
    }
}
