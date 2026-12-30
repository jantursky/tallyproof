# Design

The rules for the review UI in `web/`. The tokens are defined in `web/src/index.css`. Change them there and here together.

## Typography

Inter, self-hosted, in weights 400, 500 and 600. Body text is 14px and small text 12px. Headings are 600 with a letter-spacing of -0.025em. Numbers use tabular figures. Reason codes and hashes use the system monospace font.

There is no logo yet. The header shows the word "Tallyproof" in the heading style.

## Colour

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| background | `#ffffff` | `#171717` | page |
| card | `#ffffff` | `#1e1e1e` | cards, menus |
| muted | `#f7f7f7` | `#232323` | area around the PDF, hover, notes |
| foreground | `#262626` | `#ededed` | text |
| tertiary-foreground | `#515151` | `#c4c4c4` | check messages |
| muted-foreground | `#686868` | `#a6a6a6` | secondary text |
| primary | `#1e2a4a` | `#ededed` | filled button |
| primary-foreground | `#ffffff` | `#171717` | text on a filled button |
| border | `#ededed` | `#303030` | 1px hairlines |
| input | `#949494` | `#6b6b6b` | input borders |
| ring | `#686868` | `#a6a6a6` | keyboard focus |

A filled button is navy (`#1e2a4a`) in the light theme and off white (`#ededed`) in the dark one. There are no gradients.

### Status

| Status | Light text | Light surface | Dark text | Dark surface | Icon |
| --- | --- | --- | --- | --- | --- |
| Pass | `#17692f` | `#eef7f0` | `#6fcf8a` | `#1b2a1f` | circle with a tick |
| Fail | `#b42318` | `#fdf1f0` | `#ff9b90` | `#331d1b` | circle with a cross |
| Unknown | `#7a5000` | `#fbf5e6` | `#e6b84f` | `#2e2616` | circle with a question mark |

A status always has its icon and its word next to the colour, with no pill behind it. Status colours as text have a contrast of at least 5.9:1, and all other text at least 5.2:1.

Status colours belong to check results. A review by a person gets neutral text, "Confirmed" or "Corrected", beside the status, so it cannot be read as a pass.

### Highlights in the PDF

The PDF page is white in both themes, so highlights do not follow the theme. The active box is `#f5c400` at 30% with a 2px `#262626` outline. Other places with the same value are `#f5c400` at 15% with a dashed 1px `#686868` outline.

## Logo

Four slanted bars struck through by a check: a tally that has been verified.

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| logo-bars | `#1e2a4a` | `#c7d2fe` | the four bars |
| logo-check | `#10b981` | `#34d399` | the check |

These two colours belong to the mark and the tally marks of the review queue.
The navy is also the filled button. The status colours stay as listed above. Source files are in `design/logo/`.

## Shape

| Element | Radius |
| --- | --- |
| buttons, inputs, menus | 4px |
| images, notes, alerts, tab bar | 8px |
| cards | 14px |
| pills | 9999px |

Spacing follows a 4px scale. Shadows are black at 6% or less, and most surfaces rely on the hairline alone.

## Layout

From 1024px the document is on the left and a 480px panel is on the right, 576px from 1280px. Below that the document sits above the panel, so the highlight stays visible while a field is open. Below 640px the PDF toolbar drops the rotate buttons.

## Interaction

- Selecting a field opens it, scrolls the PDF to its evidence and highlights it.
- The panel opens on a queue of the values that do not pass. A value that fails only through a sum it shares with a wrong one waits for that one.
- Passed values are counted, drawn as tally marks up to 40 values, and listed on request.
- The queue and the field list are each one tab stop. The up and down arrow keys move through them.
- Escape cancels a correction.
- Every control has a visible focus ring. Motion is switched off when the system asks for reduced motion.
- The theme follows the system until the reviewer picks light or dark.
