# TraceBack AI design system

**Status:** Phase 01 design baseline. The interactive web prototype is built with sample-only data and no service connection. Native specifications now have Android Compose and iOS SwiftUI source implementations. Android build evidence and iOS unverified build status are recorded in their phase plans; native source is not release acceptance.

## Visual language

Use a premium, quiet security workspace: warm-white canvas, clean surfaces, confident ink, blue for primary action and navigation, teal for healthy/confirmed states, amber for uncertainty, and restrained coral for attention. Use generous breathing room, fine borders, and shallow shadows. Avoid alarmist threat graphics.

The web prototype uses Manrope for headings and DM Sans for interface/body. Native apps use platform fonts with equivalent hierarchy. Spacing follows a 4pt base; radii 10–14px; desktop controls 38–44px; mobile touch targets meet platform accessibility guidance. Font loading is currently via Google Fonts and needs production privacy/licensing review.

## Tokens

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| Canvas | #F6F8FC | #101724 | App background |
| Surface | #FFFFFF | #182230 | Cards and navigation |
| Ink | #17243B | #E8EEF8 | Primary text |
| Muted | #8290A5 | #9AAAC0 | Supporting text |
| Line | #E9EDF4 | #293648 | Dividers and outlines |
| Blue | #3178F6 | #75AAFF | Navigation/action |
| Teal | #25AA94 | #55D7C0 | Healthy/confirmed |
| Amber | #C38A31 | #F0BD62 | Unknown/pending |
| Coral | #CE6A5F | #F1887D | Attention/error |

Contrast must be checked on actual rendered combinations. Include text/icons with semantic color; never use color alone.

## Reusable component rules

- **AppShell:** responsive owner navigation, breadcrumb and theme/locale/notification controls; role-specific shells are separate.
- **PageHead:** eyebrow, title, supporting copy and one primary action.
- **Panel:** consistent surface, border, heading and optional action.
- **Device card:** label, model, sample/current status, timestamp; selection uses an outline, not fill alone.
- **Evidence card:** observation time, received time, source, accuracy and freshness together.
- **Action button:** primary, secondary, or explicitly dangerous; never optimistically claims execution.
- **Status pill:** concise text plus semantic tint. Stale, unknown, pending and unavailable are distinct.
- **Consent switch:** accessible purpose name and consequence nearby.
- **Map:** Android uses MapLibre with a position marker, accuracy area and visible attribution, paired with observation time and explicit preview/source labels. The original web design prototype used an illustration; see platform implementation documents for current integration status.
- **Toast/status:** non-blocking feedback; critical outcomes persist in page content.
- **Tables:** convert to labeled cards/rows on narrow screens; preserve status and actions.

Shared components live in apps/web/components. These are presentational, not authorization controls. Admin and retailer previews demonstrate visual direction only.

## Layout and responsive behavior

Desktop shell uses a 248px navigation rail, sticky 73px top bar, 32–38px gutters, and 12–16px card gaps. Tablet stacks content grids. Small-screen web uses a compact rail and stacked panels; native uses bottom navigation and full-width cards. Admin tables collapse to labeled rows. Critical actions remain reachable without hover.

Prototype supports a light/dark toggle and responsive breakpoints. Test keyboard use, screen readers, text scaling, contrast and reduced motion before release.

See [component library](COMPONENT_LIBRARY.md), [screen inventory](SCREEN_INVENTORY.md), [palette](COLOR_PALETTE.md), and TB-038 in [requirements](../../REQUIREMENTS.md).

## Android finder components - 2026-12-03

`FinderHome` composes the expanding map, floating header, bounded scrolling phone card and location details dialog. `SettingsLink` is a reusable full-width row with a directional icon. Native primary buttons have at least 52dp height; icon buttons use Material touch targets. The finder uses 16dp header margins, 20dp card padding, 12dp gaps and 16-28dp corner radii. Explicit primary/secondary container and muted-text colors support light and dark themes. System-bar icon appearance follows the theme. These native refinements supersede the initial generic radius/token guidance for this screen.
