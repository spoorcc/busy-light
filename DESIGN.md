# Lumnal design guide

- **Status:** Draft. Not approved. A style guide, not a requirement.
- **For:** each page that a person sees in a browser: the documentation site, the web interface and its setup pages, and the page of the simulator.
- **Read this first** when you make or change a page. The skill `frontend-design` gives the steps.
- **Source of the look:** a concept mock-up that the owner gave on 2026-12-17. The image is not stored in the repository (its
  origin and licence are not recorded). Colours marked *sampled* were measured from it; the other look rules are the assistant's proposal.
- **Source of the measures:** the official guides in section 10, read on 2026-12-25.
- **Source of section 3.7:** the skill `deslop-ui` of gwevans, which the owner chose on 2026-12-25 (section 10).

## 1. Idea

**A quiet object that glows.** The device is a calm, matte disc. Colour appears only where light carries meaning.
The documentation behaves the same way: neutral pages, generous space, and saturated colour only for state,
current and the part in focus.

| Principle | In practice |
|-----------|-------------|
| Calm first | Neutral surfaces, no decoration without a purpose |
| Light is information | Saturated colour marks a state or a signal, never a plain heading |
| Round and soft | Circles, arcs, pills and large radii; no hard boxes around content |
| Show the thing | A large view of the object or circuit, with thin leader lines to short labels |
| Two equal modes | Dark and light are both designed; neither is a filter of the other |

## 2. Which design system, and why

The basis is **IBM Carbon**. Its spacing, type sizes and breakpoints fit the two hard cases of this project: pages with much
data, and long technical text. Carbon has rules for dashboards, and its numbers are easy to apply in plain CSS.

| Page | Users | What it needs |
|------|-------|---------------|
| Documentation site | Makers and engineers, mostly at a desk | Long text, tables, and one dashboard |
| Web interface and setup | Any owner of a unit, on a phone | Few choices, large controls |
| Simulator page | Developers | Dense controls in one file |

One rule has one source, so two systems never compete:

| Subject | Source | Why not Carbon |
|---------|--------|----------------|
| Space, type sizes, breakpoints, dashboards | Carbon | - |
| Corner radius | Material 3 | Carbon's pages that were read give no radius scale. The look of the product is round |
| Size of controls | Apple and Material | Both give a size for a finger |
| Width of a page | Atlassian | It gives one width for text and one for dashboards |
| Contrast | WCAG AA, as in Fluent and Apple | - |
| Colour, fonts, shapes | Sections 4 to 7 of this guide | The product has its own look |

Fluent 2 and Ant Design were read and not chosen. They agree on the 4 px and 8 px steps and on grouping by distance, so nothing is lost.

## 3. Measures

The tokens are in `docs/site/_static/tokens.css`. Do not write another number for space, type size, radius or breakpoint.
`scripts/check_design_tokens.py` finds one that you wrote.

### 3.1 Space

| Token | Use |
|-------|-----|
| `--space-2`, `--space-4` | Inside a small label; between an icon and its text |
| `--space-8` | Between things that belong together: a title and its text, buttons in a row |
| `--space-12`, `--space-16` | Padding of a card; between cards |
| `--space-24` | Between groups; side margin on a phone |
| `--space-32`, `--space-40`, `--space-48` | Between sections |
| `--space-64`, `--space-80`, `--space-96` | Large open areas |

- Put related things near each other. Make the space around a group larger than the space inside it.

- Give the most important thing the most space around it.

- Use the same space between things of the same kind.

- Use a line or a box only when space alone does not show the group.

### 3.2 Type sizes

| Token | Use |
|-------|-----|
| `--text-12` | Labels and captions. No text is smaller |
| `--text-14` | Text in cards, tables and controls |
| `--text-16` | Body text; text in an input field |
| `--text-20` | Title of a card; opening sentence of a page |
| `--text-28` | Heading of a section; a key figure |
| `--text-32`, `--text-42`, `--text-54` | Title of a page; the first line of the home page |

### 3.3 Radius

| Token | Use |
|-------|-----|
| `--radius-4` | Colour samples, small marks |
| `--radius-8` | Pictures and items inside a card |
| `--radius-12` | Cards and tables |
| `--radius-16` | Large panels, tiles and input fields of the web interface |
| `--radius-28` | A panel that fills most of the screen |
| `--radius-full` | Pills and round buttons |

A box inside a box gets the smaller radius: outer radius minus padding, then the next token down.

### 3.4 Controls

| Token | Height | Use |
|-------|--------|-----|
| `--control` | 32 px with a mouse, 44 px with a finger | Buttons and fields of the site and the simulator |
| `--control-touch` | 44 px | Each control of the web interface |
| `--control-primary` | 56 px | The main button and the fields of the web interface |

Keep 8 px between two controls. Give a screen one main button, or two at most. A link in a sentence has no minimum height.

### 3.5 Width and breakpoints

| Window | Side margin | Columns |
|--------|-------------|---------|
| Below 672 px (`42rem`) | 16 to 24 px | One. Figures in pairs |
| 672 to 1055 px | 24 to 40 px | Up to two |
| From 1056 px (`66rem`) | 40 px | Text beside a picture or a panel; cards in up to four columns |

Text pages are at most 52em wide (832 px), so a line stays easy to read. A dashboard may be 82em (1312 px).
A page must work at 320 px without a sideways scroll. Only a wide table or drawing may scroll, inside its own box.

### 3.6 Alignment and order

- Start titles, text and boxes at one left line. Do not centre a paragraph.

- Align numbers in a table to the right, with the same number of decimals.

- Put the most important thing at the top left. The least important thing comes last.

- Use one `h1`, and do not skip a level.

- On a dashboard, show few key figures first. Show details when the user asks.

### 3.7 Less on the page

Each thing on a page must help the reader to act or to understand. Remove the rest, then look again.

Text:

- Say each fact once on a page. Delete text that explains what the page already shows.

- Use plain words. No slogans, no small line above a title, no capitals for labels, no signs such as `·` or `|` between facts.

- Give an input field one label. Write on a button what it does.

Boxes and colour:

- Give a card a border or its own background, not both a border and a shadow. Do not put a border inside a border.

- No coloured edge on a card, no gradient under a title, no decoration that moves.

- Use colour for a meaning. The state that is normal needs no badge. Only the exception gets one.

- Show a figure in large type only if the reader can act on it.

Behaviour:

- A selected or hovered thing does not change its size or its weight, so nothing moves.

- Show the summary first and open the details on request. Close long lists.

- Put the choice of the reader in the address of the page, so a link can share it.

These things stay, because they show the product: the light of an LED, the ramp in the ring and the logo, and the one colour field for each state of the
web interface.

## 4. Colour

### 4.1 The ring ramp (sampled)

The ramp runs from hot at the top of each arc to cool at the bottom.

| Token | Hex | Role |
|-------|-----|------|
| `--ring-red` | `#C52525` | alert |
| `--ring-vermilion` | `#E55E02` | active |
| `--ring-orange` | `#E57513` | ramp step |
| `--ring-amber` | `#E6A01C` | sync, caution |
| `--ring-sand` | `#E6D09E` | ramp step, glow of the centre LEDs |
| `--ring-teal` | `#308C89` | ready, links |
| `--ring-deep` | `#1E4E5A` | ramp end |

### 4.2 Surfaces and text

| Token | Dark | Light | Source |
|-------|------|-------|--------|
| `--bg` | `#1B1E23` | `#F4F3EE` | sampled |
| `--surface` | `#25292F` | `#FFFFFF` | proposal |
| `--text` | `#F4F3EE` | `#1B1E23` | proposal |
| `--text-muted` | `#B4B7BC` | `#55585E` | proposal |
| `--line` | `#3A3F46` | `#DAD8D0` | proposal |

The light background is a warm off-white, not pure white. The dark background is a blue-grey, not black.

### 4.3 Contrast rules (computed from the sampled values)

Text needs 4.5:1. Large text and graphic marks need 3:1.

| Colour | On dark `#1B1E23` | On light `#F4F3EE` | Use for text |
|--------|------------------|-------------------|--------------|
| red | 2.9 | 5.2 | light only |
| vermilion | 4.7 | 3.2 | dark only |
| orange | 5.5 | 2.8 | dark only |
| amber | 7.5 | 2.0 | dark only |
| sand | 11.1 | 1.4 | dark only |
| teal | 4.2 | 3.6 | large text and marks only |
| deep | 1.8 | 8.2 | light only |

For links use `--ring-deep` on light (8.2:1) and `#5FBDB8` on dark (proposal, a lighter teal).

**State pills.** The mock-up puts white text on all four. White on amber is 2.2:1, on vermilion 3.5:1 and on teal
4.0:1, which is too low for small text. Use dark text (`#1B1E23`) on amber and vermilion, white on red, and white
on a darker teal `#246F6D` (proposal).

## 5. Never colour alone

Red, orange and amber look alike to many people. Every state also has a second cue.

| State in the mock-up | Colour | Word | Ring shape |
|----------------------|--------|------|------------|
| Ready | teal | READY | two complete arcs |
| Active | vermilion | ACTIVE | moving segments |
| Alert | red | ALERT | bell mark |
| Sync | amber | SYNC | four centre dots |

These four states come from the mock-up. They are **not** product requirements. The states of the device are
defined only by approved requirements, and this table must follow them.

## 6. Type

| Use | Style |
|-----|-------|
| Wordmark | `LUMNAL`, capitals, very heavy, rounded |
| Labels | Sentence case, small, in the muted colour. Monospace only for text that a machine reads |
| Callouts | Sentence case, small |
| Body | Sentence case, regular, line height about 1.65 |

Use fonts that ship with the site or with the system. Do not load a font from another host (plan 28, C5).
The site uses Nunito (headings and wordmark) and Inter (body), both SIL OFL and served by the site.

## 7. Shapes and components

| Component | Description |
|-----------|-------------|
| Disc | The device from above: a circle with two arcs of 16 dots and 4 centre dots |
| Arc | A thick band with rounded ends; open at the top and the bottom |
| Glow | A soft halo in the colour of a lit element; only for lit elements |
| Callout | A thin leader line, a small dot on the part, a two-line label |
| Lens | A round inset that shows what is inside, such as the board |
| Swatch | A plain filled circle |
| Pill | A fully rounded label with a state word |
| Card | A surface with a radius of 12 px. A border if you can select it, no shadow |

Space, radius and size come from section 3.

## 8. How this applies

| Where | Application |
|-------|-------------|
| Documentation site | Furo theme variables from section 4 for both modes; teal links; a pill only for a draft or an open item |
| Circuit simulations | Background follows the page mode; energy and current in amber; warnings in red with the word |
| Diagrams | Neutral boxes and lines; colour only for the path that the text explains |
| Images of the board | Lens inset on a disc, with callouts |

Applied so far to the documentation site: both modes, the logo, the ring illustration, the board maps and
the circuit panels (`docs/site/_static/custom.css`, `scripts/docs_art.py`). The diagrams and the product
are not changed. Safety messages keep the format of `docs/standards/writing.md`: the signal word
first, then the hazard.

## 9. Check a page before you finish

1. Run `python3 -I scripts/check_design_tokens.py`.
2. Build the site, then run `python3 scripts/design_shots.py`. It opens each page at 390, 700 and 1440 px, light and dark.
3. Correct each finding.
4. Look at the pictures in `build/design`. Compare them with the list below.
5. Correct what you see, and do steps 1 to 4 again.

Look for things that a number does not find:

- Is the most important thing the first thing you see?

- What can you delete? (section 3.7)

- Do round things look round, and centred things centred?

- Do edges line up from box to box?

- Is the space inside a group smaller than the space around it?

- Can you see each icon and each control on its background, in both themes?

- Is a row or a column almost empty?

- Is each fact on the page still true?

## 10. Sources

Read on 2026-12-25. This guide uses short facts from them, not their text.

| Guide | Pages read | Facts used |
|-------|-----------|------------|
| [IBM Carbon](https://www.carbondesignsystem.com/building-blocks/foundations/spacing/overview) | Spacing, 2x Grid (overview, guidelines), type sets, dashboards | Space steps 2 to 96 px; sizes 12 to 54 px; breakpoints 672 and 1056 px; order and white space on dashboards |
| [Material 3](https://m3.material.io/foundations/layout/understanding-layout/overview) | Layout, grids, spacing, breakpoints, structure, corner radius | Radius steps; inner radius rule; 48 px touch and 44 px pointer targets; 8 px between targets |
| [Apple HIG](https://developer.apple.com/design/human-interface-guidelines/layout) | Layout, typography, accessibility, buttons. The first part of each page was read in full, the rest as a summary | 44 px controls; one or two main buttons; order from the top left |
| [Fluent 2](https://fluent2.microsoft.design/layout) | Layout, shapes, typography, accessibility | Contrast 4.5:1 and 3:1; no sideways scroll at 320 px |
| [Atlassian](https://atlassian.design/foundations/spacing) | Spacing, grid, radius, typography | Which space for which job; narrow page for text (864 px) and wide page for dashboards (1296 px) |
| [deslop-ui](https://github.com/gwevans/skills), commit 245764e | The whole skill. It has no licence file, so section 3.7 uses its ideas in our own words | Section 3.7 |
| [Ant Design](https://ant.design/docs/spec/layout) | Layout, proximity, alignment, contrast, repetition, data display, grid | Right-aligned numbers; at most four boxes in a row |

Not read: other pages of these guides, and their component pages.

## 11. Differences from the current design

The mock-up is a concept. It does not show the real housing, button or connector positions, and it does not
change them. The real housing model and board are in `mech/` and `hw/kicad/`.
