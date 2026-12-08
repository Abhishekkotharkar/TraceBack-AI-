package ai.traceback.android

import ai.traceback.android.domain.ImeiValidator
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ImeiValidatorTest {
    @Test fun acceptsChecksumValidImei() { assertTrue(ImeiValidator.isValid("490154203237518")) }
    @Test fun rejectsWrongCheckDigit() { assertFalse(ImeiValidator.isValid("490154203237519")) }
    @Test fun rejectsWrongLengthAndNonDigits() {
        assertFalse(ImeiValidator.isValid("49015420323751"))
        assertFalse(ImeiValidator.isValid("49015420323751x"))
    }
}
