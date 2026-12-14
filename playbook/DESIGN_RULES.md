# Design Rules

What goes on screen, and what never does. These rules apply to every brand and every style. A brand file may override the colour rule, never the contrast rule. A brief may override a rule for one named place in one video ("a gradient behind the logo in the last shot"), and the storyboard records the override.

Values marked *starting value* are tested on the first real video and changed here if they fail.

## Sources

Adapted for video from two free guides by Koladele Olaitan ([@publikphigor](https://publikphigor.com)), which are free to use, share and change:

- **Unvibe**: house rules for websites that do not look AI-made.
- **Flyer Carousel**, from the guide *Studio-quality design for your brand*: rules for bold social slides.

Caption timing follows the Netflix English (USA) Timed Text Style Guide.

The image service the guide offers (ToAPIs) is not used. Graphics are drawn in code or come from the brand's own footage.

All sizes below are for a frame 1080 px wide. For other widths, scale in proportion.

---

## 1. Words on Screen

A text card (any text that is not a caption) holds at most **12 words**.

It stays on screen for at least

$$t = \frac{\text{words}}{3} + 1 \text{ seconds}$$

and never less than 2 seconds. That allows about 3 words per second, plus a second to notice the card. *Starting value.*

Sentence case. No ALL CAPS sentences.

## 2. Captions

| Rule | Value |
|------|-------|
| Lines per caption | At most 2 |
| Characters per line | At most 42 on 16:9; about 28 on 9:16 (*starting value*) |
| Reading speed | At most 20 characters per second |
| Time on screen | From 5/6 of a second to 7 seconds |

Captions are built from a corrected transcript, never straight from Whisper (see the Whisper test in the playbook).

Word-by-word captions (one to three words at a time) are used only when the video's style file asks for them.

## 3. Type

| Text | Size |
|------|------|
| Headlines | 72–120 px |
| Body text | 48–64 px |
| Captions | 56–64 px |
| Anything | Never under 40 px |

*Starting values.*

**Faces.** Each brand file picks at most two families and says in one line why. These are never used: Inter, Roboto, Poppins, Montserrat, Open Sans, Lato, Archivo (including Archivo Black), DM Sans, Manrope, Plus Jakarta Sans, Space Grotesk, any face with "Grotesk" or "Grotesque" in its name, Geist, Funnel, Instrument Serif, Playfair Display and Fraunces. Heavy display faces that are allowed include Anybody, Bowlby One, Dela Gothic One and Climate Crisis.

**Font files.** ffmpeg needs the font file itself, so every face a brand uses is kept in `brands/fonts/<family>/` with its licence file. Only fonts under an open licence that allows sharing, such as the SIL Open Font License, go in.

## 4. Contrast

Every piece of text meets this ratio against what is behind it:

$$\text{ratio} = \frac{L_{\text{lighter}} + 0.05}{L_{\text{darker}} + 0.05}$$

where $L$ is relative luminance, from 0 (black) to 1 (white).

| Text | Minimum ratio |
|------|---------------|
| Under 100 px tall | 4.5 : 1 |
| 100 px tall or more | 3 : 1 |

Footage changes every frame, so text never sits straight on footage. It sits on a **solid panel** or a **scrim** (a see-through panel), and the ratio is worked out for the worst case: the scrim over pure white footage and over pure black footage. Both must pass.

White text on a black scrim, over white footage:

| Scrim opacity | Grey it becomes | Ratio with white text |
|---------------|-----------------|-----------------------|
| 50% | #808080 | 3.98 : 1 (fails) |
| 55% | #737373 | 4.76 : 1 |
| 60% | #666666 | 5.74 : 1 |

So a black scrim under white text is at least **60%** opaque. Other colour pairs are worked out the same way, and the numbers go in the brand file.

`check_video.py` also samples frames behind each piece of text and fails any below its minimum (from milestone 11).

## 5. Safe Margins

Text and logos stay clear of two areas, and `check_video.py` tests both (from milestone 11):

1. A fixed margin of **60 px** from every edge.
2. Each platform's buttons and captions, as recorded in `PLATFORMS.md`.

Footage may run to the edge, but anything that has to be seen (a face, the work in hand) stays at least 60 px from the left and right edges: TikTok cuts about 36 px off each side on screens taller than 9:16 (see `PLATFORMS.md`). Text never overlaps other text, a logo or a pop-up card.

## 6. Colour

Flat colour only: no gradients, glows or glowing blobs. Most of the frame is the footage and neutral panels; the brand's accent colour marks the one thing that matters on screen. No purple-to-blue colour schemes.

House default: cool colours, no warm grounds (beige, cream, sand, amber, terracotta). A brand file may override this, never the contrast rule.

## 7. Motion of Graphics

Text cards, lower thirds and pop-up cards enter and leave in **150–400 ms**, eased, by fading or by sliding at most **54 px** (5% of the frame width; *starting value*). No bounce, overshoot, typewriter effect or spin.

Cuts, footage speed and pacing belong to the style file.

## 8. Opening Frame

The first second and the cover image are planned in the storyboard as their own items. Each shows something unexpected that belongs to the subject. A plain title card fails this rule. `make_video.py` exports the cover as a PNG with its card, with the draft for approval and with each full render.

## 9. Highlight

Each brand file names one highlight idea that comes from the brand, used sparingly. Bold alone, a coloured word, a marker highlight or gradient text do not count.

## 10. Tells to Remove

Never used:

- Small capital labels above a headline ("OUR STORY")
- Words in pill shapes joined with · or •
- Gradients, glow and glowing blobs
- Emoji used as icons, sparkles for anything "AI"
- Decorative numbering (01, 02, 03); real steps may keep their numbers
- Thick coloured bars beside text
- Purple-to-blue colours
- Hype words: "Unlock", "Empower", "Seamless", "Elevate", "Supercharge", "Revolutionise", "game-changer", "premium", "world-class", "cutting-edge"
- Three-part slogans ("Fast. Simple. Secure.")
- A whoosh sound on every cut
- A zoom punch-in on every cut
- Stock "subscribe" animations
- AI voice-over
- Emoji scattered through captions

The bans on whooshes and zoom punch-ins are on using them on every cut. A punch-in on a key moment and a subtle, licensed sound effect are allowed, as `EDITING_CRAFT.md` sections 5 and 7 say.

## 11. Check Before Export

- [ ] Every text card within 12 words and on screen long enough (section 1)
- [ ] Captions within 2 lines, the line length and 20 characters per second (section 2)
- [ ] No text under 40 px; faces not on the banned list (section 3)
- [ ] Every text colour's worst-case ratio worked out and passing; sampled frames pass (section 4)
- [ ] Nothing in the 60 px margin or the platform's button areas; nothing overlaps (section 5)
- [ ] No gradients; accent colour used for one thing per screen (section 6)
- [ ] Graphics move within 150–400 ms and 54 px (section 7)
- [ ] Opening second and cover image planned (section 8)
- [ ] Every word, name and figure spelled and checked
- [ ] None of the tells in section 10
