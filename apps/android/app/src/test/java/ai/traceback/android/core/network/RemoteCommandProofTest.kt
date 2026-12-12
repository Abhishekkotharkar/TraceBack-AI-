package ai.traceback.android.core.network

import org.junit.Assert.assertEquals
import org.junit.Test

class RemoteCommandProofTest {
    @Test fun canonicalPullMatchesServerProtocol() {
        val value = RemoteCommandProof.canonical("commands-pull", "install-id", 4, 1_800_000_000L, "nonce-value")
            .toString(Charsets.UTF_8)
        assertEquals("traceback-commands-pull-v1|install-id|4|1800000000|nonce-value", value)
    }

    @Test fun acknowledgementBindsCommandOutcomeAndFailureCode() {
        val value = RemoteCommandProof.canonical("command-ack", "install-id", 4, 1_800_000_000L, "nonce-value", "cmd-id", "failed", "permission_denied")
            .toString(Charsets.UTF_8)
        assertEquals("traceback-command-ack-v1|install-id|4|1800000000|nonce-value|cmd-id|failed|permission_denied", value)
    }
}
