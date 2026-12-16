# Lumnal look and feel

- **Status:** Draft. Not approved. A style guide, not a requirement.
- **Source:** a concept mock-up that the owner gave on 2026-12-17. The image is not stored in the repository (its
  origin and licence are not recorded). Colours marked *sampled* were measured from it; everything else is the
  assistant's proposal.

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

## 2. Colour

### 2.1 The ring ramp (sampled)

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

### 2.2 Surfaces and text

| Token | Dark | Light | Source |
|-------|------|-------|--------|
| `--bg` | `#1B1E23` | `#F4F3EE` | sampled |
| `--surface` | `#25292F` | `#FFFFFF` | proposal |
| `--text` | `#F4F3EE` | `#1B1E23` | proposal |
| `--text-muted` | `#B4B7BC` | `#55585E` | proposal |
| `--line` | `#3A3F46` | `#DAD8D0` | proposal |

The light background is a warm off-white, not pure white. The dark background is a blue-grey, not black.

### 2.3 Contrast rules (computed from the sampled values)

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

## 3. Never colour alone

Red, orange and amber look alike to many people. Every state also has a second cue.

| State in the mock-up | Colour | Word | Ring shape |
|----------------------|--------|------|------------|
| Ready | teal | READY | two complete arcs |
| Active | vermilion | ACTIVE | moving segments |
| Alert | red | ALERT | bell mark |
| Sync | amber | SYNC | four centre dots |

These four states come from the mock-up. They are **not** product requirements. The states of the device are
defined only by approved requirements, and this table must follow them.

## 4. Type

| Use | Style |
|-----|-------|
| Wordmark | `LUMNAL`, capitals, very heavy, rounded |
| Section labels | Capitals, bold, small letter spacing (for example `DARK MODE`) |
| Callouts | Capitals, regular, small |
| Body | Sentence case, regular, line height about 1.65 |

Use fonts that ship with the site or with the system. Do not load a font from another host (plan 28, C5).
The site uses Nunito (headings and wordmark) and Inter (body), both SIL OFL and served by the site.

## 5. Shapes and components

| Component | Description |
|-----------|-------------|
| Disc | The device from above: a circle with two arcs of 16 dots and 4 centre dots |
| Arc | A thick band with rounded ends; open at the top and the bottom |
| Glow | A soft halo in the colour of a lit element; only for lit elements |
| Callout | A thin leader line, a small dot on the part, a two-line label |
| Lens | A round inset that shows what is inside, such as the board |
| Swatch | A plain filled circle |
| Pill | A fully rounded label with a state word |
| Card | A surface with a radius of 12 px and a soft shadow; no border in light mode |

Spacing uses a grid of 8 px. Radii are 12 px for cards and 999 px for pills.

## 6. How this applies

| Where | Application |
|-------|-------------|
| Documentation site | Furo theme variables from section 2 for both modes; teal links; pills for document status |
| Circuit simulations | Background follows the page mode; energy and current in amber; warnings in red with the word |
| Diagrams | Neutral boxes and lines; colour only for the path that the text explains |
| Images of the board | Lens inset on a disc, with callouts |

Applied so far to the documentation site: both modes, the logo, the ring illustration, the board maps and
the circuit panels (`docs/site/_static/custom.css`, `scripts/docs_art.py`). The diagrams and the product
are not changed. Safety messages keep the format of `docs/standards/writing.md`: the signal word
first, then the hazard.

## 7. Differences from the current design

The mock-up is a concept. It does not show the real housing, button or connector positions, and it does not
change them. The real housing model and board are in `mech/` and `hw/kicad/`.
