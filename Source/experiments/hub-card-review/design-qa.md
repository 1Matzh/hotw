# HOTW Hub character cards and loading state

Source visual truth: `reference.png` in this directory, copied from `C:/Users/mathe/AppData/Local/Temp/codex-clipboard-283e6cd6-7ce0-42e8-8530-3001483c29b0.png`.

Implementation evidence: `../ui-grip/hotw-hub.png`, `../ui-grip/hotw-hub-character-card.png`, `../ui-grip/hotw-hub-catalog-loading.png`, and `comparison.png` in this directory.

## Scope and normalization

The source is a 419 × 638 annotated card reference. The implementation keeps HOTW's established 230-pixel card width, blue-gray palette, orange actions, Inter font and real character portraits. The focused comparison places the original reference next to a 230 × 300 implementation card scaled to 398 pixels wide. No source artwork or annotations are reproduced as interface content.

Full-view captures use 960 × 660 and 1920 × 1080 CSS viewports with deviceScaleFactor 1. A 570 × 480 viewport verifies the minimum supported window. The compared states are a populated catalog, a character with a dated update, and a pending catalog request. The native in-app browser could not initialize its kernel assets; verification used the project's existing Edge browser test workflow with the actual bundled HTML/CSS/JS and a mocked native bridge.

## Findings

No actionable P0, P1 or P2 findings remain in the requested scope.

- **Typography:** full character names remain readable and wrap naturally. Inter at 14 px / 650 for names, 11 px for credits and 10 px for metadata retains hierarchy at the existing compact density. Author names use the app's orange token.
- **Spacing and layout:** the portrait has the reference's 16:9 proportions, followed by name/author, metadata and a separate footer. The author/date separator now reaches both outer card borders. Text and date content keep their 12 px inset. Fixed-width rows remain aligned from left to right.
- **Colors:** existing HOTW blue-gray surfaces and orange actions are preserved. A lighter footer and fine dividers separate download controls and size information.
- **Images and icons:** real supplied character portraits are contained without stretching. Bootstrap Icons 1.11.3 supplies the update, publication and file-size icons. No generated substitute imagery is used.
- **Copy and content:** crossed-out source categories, description and popularity counters are omitted. The latest user instruction overrides the initial conditional annotation: every card shows an update indicator. Missing date metadata uses a dash rather than an invented date. The loading state has an accessible label and centered circular indicator without visible loading text.

## Comparison history

1. Initial implementation matched the reference's inset author/date divider. Browser checks passed for dates, loading, download/removal, infinite scrolling and responsive layout.
2. The user's next revision requested a full-width divider. This spacing issue was fixed with negative horizontal margins around the metadata row and matching inner padding. New browser assertions verify both divider edges against the outer card borders. Updated card and full-view screenshots were captured and compared again.

## Interaction verification

Passed: pending catalog request, centered spinner, successful response, failed request recovery, aria-busy reset, persistent update indicators, publication dates, full names without clipping, full-width separators, sorting, app update flow, download progress, removal confirmation, local-library navigation, infinite scrolling without extra catalog requests, window controls and minimum-size layout. Browser console errors: none. Reduced-motion preferences disable spinner rotation while preserving its loading status.

final result: passed
