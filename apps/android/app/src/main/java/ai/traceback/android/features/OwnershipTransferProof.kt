package ai.traceback.android.features

/** Canonical bytes signed by the existing Android Keystore installation key. */
object OwnershipTransferProof {
    fun payload(transferId: String, challenge: String, buyerUserId: String, ownershipEpoch: Int): ByteArray {
        val uuid = Regex("^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89aAbB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$")
        require(uuid.matches(transferId)) { "Transfer ID must be a UUID." }
        require(uuid.matches(buyerUserId)) { "Buyer account ID must be a UUID." }
        require(challenge.matches(Regex("^[A-Za-z0-9_-]{32,128}$"))) { "Possession challenge is invalid." }
        require(ownershipEpoch > 0) { "Current ownership epoch is unavailable." }
        return "traceback-transfer-v1:$transferId:$challenge:$buyerUserId:$ownershipEpoch".toByteArray(Charsets.UTF_8)
    }
}
