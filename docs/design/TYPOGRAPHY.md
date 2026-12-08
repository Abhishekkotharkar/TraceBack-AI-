# Typography

Use system fonts for native apps and a system UI stack for web initially, reducing font-download dependencies. If a branded font is chosen later, verify licensing and Devanagari coverage before adoption.

Proposed roles: display for page titles, heading for sections, body for instructions, label for controls, and tabular numerals for evidence times. Avoid tiny captions for permission consequences or stale-data notices.

Support platform dynamic type and browser zoom without truncating critical controls. Let Hindi text wrap naturally; do not force equal-width button labels across languages. Dates and identifiers need distinct accessible labels.

See [localization](LOCALIZATION.md), [accessibility](ACCESSIBILITY.md), and [component library](COMPONENT_LIBRARY.md). Actual sizes are selected with rendered device examples during implementation.
