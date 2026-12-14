# midesyarncreation

**Brand name:** Mide's Yarn Creation (monogram MYC)  
**Handle:** @midesyarncreation  
**Platform:** TikTok (9:16)  
**Upload route:** TikTok app on Android (72 MB file limit; see `playbook/PLATFORMS.md`)

## What She Makes

Crochet pieces, made to order. The main line is crochet hijabs (hoods), in black, white, cream-gold, mustard-gold and sparkle yarns. Her card also lists hats, throw pillows, bedsheets, table mats, duvets, baby dresses, shirt-and-shorts sets, bikinis, bags, tote bags and purses. Her footage also shows scrunchies, hoop earrings, beanies, granny-square bags, a crop-top-and-skirt set, a baby wrap and packed orders.

## Tone

**Creative, professional, engaging.** On-screen text is short and plain, says what the piece is and what it is made of, and never claims quality ("premium", "best"): the piece shows it. Hype words and the other tells in `playbook/DESIGN_RULES.md` section 10 are never used.

## Colours

Taken from her card's design file (a WhatsApp copy, 14 December 2026), so each value may be a point or two off. If the designer's original file turns up, its exact values replace these.

| Job | Colour | Hex | Contrast |
|-----|--------|-----|----------|
| Text panels | Purple | `#A53692` | White text on it: 5.93 : 1 |
| Text on purple | White | `#FFFFFF` | 5.93 : 1 |
| One key detail: the highlight strand, or a price | Yellow | `#FFEC25` | On purple: 4.88 : 1 |
| "Creation" in the logo, and large text on white only | Red | `#E3353B` | On white: 4.34 : 1 (100 px text or larger only); on purple: 1.37 : 1, never |
| Decoration on light backgrounds only | Lavender | `#C6A1C6` | On purple: 2.63 : 1, never for text or the highlight |
| Monogram | Black | `#000000` | — |

**Panels are solid purple, never see-through.** Her purple is light enough that a scrim loses contrast fast: over white footage, white text needs at least 90% opacity (4.92 : 1), and yellow passes only on a solid panel (4.88 : 1). A solid panel keeps both passing and matches her card exactly.

**Yellow marks one thing per text card:** the highlighted word or a price, never both.

## Look

After colour matching, a light, neutral finish: contrast ×1.05 and saturation ×1.05, with no colour tint, so the yarn's real colour stays true. Her purple stays in the panels, logo and dips, not in the footage.

## Type

| Use | Face | Why |
|-----|------|-----|
| Headlines and prices | Oswald Bold | A bold, narrow sans like the "Mide's Yarn" lettering on her card |
| Body text and captions | Atkinson Hyperlegible (Regular, Bold) | Designed so letters are easy to tell apart at small sizes |

Font files: `brands/fonts/oswald/` and `brands/fonts/atkinson-hyperlegible/`, each with its SIL Open Font License. `Oswald-Bold.ttf` is the 700 weight taken from Oswald's variable font.

**Prices are set in Oswald.** Atkinson Hyperlegible has no naira sign (₦); Oswald does.

The script lettering of "Creation" on her card stays in the logo; thin script breaks up at video sizes.

## Highlight

A drawn strand of yellow yarn under the highlighted word, slightly wavy, as if just pulled from the ball. At most once per text card, and not on a card that shows a price in yellow.

## Logo

Redrawn as vectors from her card's design file, keeping its shapes and colours, in `brands/assets/midesyarncreation/`:

| File | Use |
|------|-----|
| `logo-colour.svg` | Black monogram, purple "Mide's Yarn", red "Creation"; on white or light backgrounds |
| `logo-white.svg` | All white; on purple panels |
| `monogram-black.svg`, `monogram-white.svg` | The MYC monogram alone, for small spaces |

Each SVG has a PNG copy, 1080 px wide, rendered from it; the tools use the PNGs. If the logo changes, both are made again.

The colours, font files and logo files the tools use are in `brands/midesyarncreation.yaml`, which must match this file.

The logo is hers. Like all brand assets, it is not covered by the repository's MIT License.

## Contact Details

**Orders:** by DM on WhatsApp, 07038427690, the number printed on her card. She has agreed to it being shown in videos and in this public file. Her TikTok handle, @midesyarncreation, goes with it on closing cards.

## Footage

Her original phone footage only, from her phone's gallery. Not used:

- Videos saved out of TikTok, which carry the TikTok logo and handle burned into the picture (the `watermark-…` files in her folder, which were later shared by Xender).
- Copies that came through WhatsApp or another app at 720 × 1280, when the original exists: they are enlarged 1.5× to fill a 1080 × 1920 master and look soft.

She has agreed to stills from her footage appearing in `examples/`. She has agreed to her area (Tanke, Ilorin) being named in this public file. Her child models some pieces (seen from behind in the hijab clips); as the child's parent, she has agreed to those clips and their stills being used, here and in `examples/`.

**File names in a video's `raw/` folder:** `product-colour-view-NN`, lower case with hyphens, for example `hijab-mustard-gold-left-01.jpg` or `baby-wrap-blue-flat-card-01.mp4`. Views: front, back, left, right, flat, flat-card, worn, packed, making. Files are renamed when copied into `raw/`, and the phone's original file name goes in that clip's `note` in the storyboard.

## Words for Whisper

She uses both US and UK stitch names, so both are listed.

- **Names:** Mide, Mide's Yarn Creation, midesyarncreation, MYC, Tanke, Ilorin
- **Yarns:** yeye wool, baby lamb, T-shirt yarn, twine yarn
- **Tools:** crochet hook, measuring tape, darning needle, stitch marker, tension ring, scissors
- **Products:** hijab, hood, scrunchie, beanie, tote bag, purse, granny square, throw pillow, table mat, baby dress
- **Stitches (US):** chain, slip stitch, single crochet, half double crochet, double crochet, treble crochet, magic ring
- **Stitches (UK):** double crochet, half treble crochet, treble crochet, double treble crochet

The same name means different stitches in the two systems (US single crochet is UK double crochet). Captions follow what she says; they never translate between systems.
