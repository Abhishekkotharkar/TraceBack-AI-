package ai.traceback.android.features

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class OwnershipTransferProofTest {
    private val transferId = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    private val buyerId = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    private val challenge = "abcdefghijklmnopqrstuvwxyz1234567890ABCDEFG"

    @Test fun encodesTheExactServerVerifiedProof() {
        val actual = OwnershipTransferProof.payload(transferId, challenge, buyerId, 7).toString(Charsets.UTF_8)
        assertEquals("traceback-transfer-v1:$transferId:$challenge:$buyerId:7", actual)
    }

    @Test fun rejectsMalformedProofInputsBeforeSigning() {
        assertThrows(IllegalArgumentException::class.java) { OwnershipTransferProof.payload("bad", challenge, buyerId, 1) }
        assertThrows(IllegalArgumentException::class.java) { OwnershipTransferProof.payload(transferId, "short", buyerId, 1) }
        assertThrows(IllegalArgumentException::class.java) { OwnershipTransferProof.payload(transferId, challenge, buyerId, 0) }
    }
}
