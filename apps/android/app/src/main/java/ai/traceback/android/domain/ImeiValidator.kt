package ai.traceback.android.domain

object ImeiValidator {
    fun isValid(value: String): Boolean {
        if (!value.matches(Regex("^\\d{15}$"))) return false
        val sum = value.dropLast(1).reversed().mapIndexed { index, char ->
            val digit = char.digitToInt() * if (index % 2 == 0) 2 else 1
            if (digit > 9) digit - 9 else digit
        }.sum()
        return (sum + value.last().digitToInt()) % 10 == 0
    }
}
