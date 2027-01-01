# Design principles

Read this before changing a screen, a chart or an image. The values below are the ones in `demo/index.html`; if the two differ, the code is right and this file needs an update.

## The look

An internal application of a large institution: calm, bright, precise. The reader works with it all day or has two minutes before a meeting.

- **Typeface:** Urbanist, shipped with the demo in `demo/fonts`. Large headings and amounts are light (300), text is 500, emphasis is 600.
- **Figures:** tabular and lining, so amounts line up in a column.
- **Ground:** light blue with a soft glow. One panel per screen goes from dark to bright blue and holds the most important thing.
- **Theme:** the demo is dark for everyone (owner's decision, 1 January 2027). The light values below stay in the code; a choice between the two comes with the product for institutions. No work goes into the light theme until then.

| Role | Light | Dark |
|---|---|---|
| Ground | `#eef1fc` | `#0a0d2b` |
| Sheet | `#ffffff` | `#141843` |
| Text | `#14152b` | `#f1f3ff` |
| Secondary text | `#4c5072` | `#b9bfe6` |
| Main colour | `#2a2fb0` | `#c9d1ff` |
| Holds | `#17634a` on `#e2f5ec` | `#8fe0bd` on `#143c40` |
| Not enough evidence | `#7a5100` on `#fff3d3` | `#ffd57a` on `#3d3222` |
| Does not hold | `#a8291d` on `#fdece8` | `#ffab9d` on `#46202f` |
| Too much paid | `#4450e6` | `#6f7cf5` |
| Too little paid | `#b86a00` | `#c98500` |
| Accent on the panel | `#ffcb52` | `#ffcb52` |

Typeface, light and colours are settled. Layout is still being improved.

## Measures

Shared by all products of the owner since 1 January 2027. The demo does not follow them everywhere yet. A screen moves to them when it is being worked on anyway, not in one sweep.

- **Space:** 8, 16, 24, 32, 48, 64, 96 pixels, and 4 or 12 inside small parts.
- **Text:** 14, 16, 18, 22, 28, 36, 48, 64 pixels. Body text is 16, nothing is smaller than 14.
- **Corners:** at most four values. **Screen widths where the layout changes:** at most three.
- A value is defined once in the code and used by its name, as the colours already are.

## Rules for a screen

1. The answer comes first: the result, the amount and the difference, then the evidence.
2. The layout follows the task. Do not repeat the same panel with white boxes under it on every screen.
3. Someone who does not know the sector can tell what the screen shows. If a picture needs a paragraph of explanation, change the picture.
4. Colour is never the only sign. A result always has its name next to it.
5. An amount paid by mistake is not green, whichever direction it goes.
6. Text is short and formal: "Yıllık limit tükenmiş". No slogans, questions or chat tone.
7. A button that does nothing is not shown. Neither is a feature that does not exist.
8. Loading, empty, failed and partly loaded screens look different from each other. A system error never looks like "does not hold".

## Rules for a chart

1. Pick the form that answers the question. A bar chart is fine when it is the clearest one.
2. Position and size carry a value. Decoration that measures nothing, such as a glowing sphere, stays out.
3. Depth may be used to build a scene, for example to show how the parts of an installation fit together. Bars and pies are never three-dimensional.
4. Important points carry their label on the picture: case number, finding, amount.
5. The same numbers are available as a table.
6. Every number is calculated from the demo data.
7. The decision graph draws only connections that the audit used. It shows where to look and does not claim a cause.

## Before a screen is done

- Look at it at 1440, 1024, 768 and 375 pixels, in every theme it supports. Nothing is cut off inside a box either: a page without a scroll bar can still hide a column.
- Text contrast is at least 4.5:1, and 3:1 for large text and for lines that carry meaning.
- Everything works with the keyboard, the focus is visible, and buttons are at least 44 pixels high.
- "Reduce motion" is respected.
- Nothing is loaded from the internet: no fonts, scripts or images.
- Compare before and after. The owner decides whether the new one stays.

## Learning from others

Look at real products and official design guides before a new screen, and write down what was taken from where. Do not copy a screen, an icon or a drawing.
