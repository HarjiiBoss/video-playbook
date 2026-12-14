# Brands

One file per brand: name, handles, colours, type, tone, the words Whisper should know, and rules for footage.

| Brand | File | Status |
|-------|------|--------|
| midesyarncreation (Mide's Yarn Creation, crochet, TikTok) | `midesyarncreation.md` | Written (milestone 6) |
| Business brand (X and YouTube, for Nigerian small-business owners) | Not created | Waiting for the Brand Doc (milestone 9) |

A brand file may override the house colour rule in `playbook/DESIGN_RULES.md`. It never overrides the contrast rule.

Font files for every brand go in `brands/fonts/<family>/`, with their licence file (see section 3 of `playbook/DESIGN_RULES.md`).

Logos and other brand graphics go in `brands/assets/<brand>/`. They belong to the brand and are not covered by the MIT License.

Each brand also has `brands/<brand>.yaml`: the colours, font files and logo files the tools read. The Markdown file holds the reasons and contrast ratios; the two must match.
