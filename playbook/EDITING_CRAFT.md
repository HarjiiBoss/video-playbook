# Editing Craft

How a video is cut, timed and finished. DESIGN_RULES.md says what may appear on screen; this file says how shots are put together. Each rule names the storyboard field that applies it and the recipe that builds it.

Values marked *starting value* are tested on a real video and changed here if they fail. A field marked *from milestone N* is read by the tools once its recipe is built; until then it is written in the storyboard as a plan and done by hand.

---

## 1. Editing in Passes

A video is edited in this order. Each pass finishes before the next starts, so later passes never undo earlier ones.

| Pass | What is settled | Where |
|------|-----------------|-------|
| 1. Assembly | Which shots, in story order | `shots` in the storyboard |
| 2. Rough cut | In and out points, speed | `in`, `out`, `speed` |
| 3. Fine cut | Cut types, rhythm, transitions, speed ramps, punch-ins | Sections 2 to 5 below |
| 4. Sound | Voice clean-up, music, ducking, room tone, sound effects | Section 7 |
| 5. Colour | Colour match, then brand look | Section 6 |
| 6. Graphics | Text cards, captions, logo | DESIGN_RULES.md; section 8 |
| 7. Export | Masters, compression, cover | PLATFORMS.md |

A draft can be shown after any pass. The approval gate comes after pass 6.

## 2. Cuts

| Cut | Use it when | Storyboard |
|-----|-------------|------------|
| Hard cut | The default between shots | `transition_in: cut` (or nothing) |
| Cut on action | A movement starts in one shot and finishes in the next: the cut lands mid-movement, so the eye follows it across | `cut: action` on the second shot |
| Match cut | Two shots share a shape, colour or movement (thread on the cone, then the same white in the finished piece) | `cut: match` |
| Jump cut | Deliberately, to compress time within one shot or to tighten speech; never by accident | `cut: jump` |
| J-cut | The next shot's sound starts before its picture, leading the viewer in | `audio_lead: 0.5` (seconds) on the next shot; *from milestone 10* |
| L-cut | This shot's sound carries on over the next shot's picture | `audio_tail: 0.5` on this shot; *from milestone 10* |

`cut:` records intent for the review passes; the tools cut the same way for all three.

## 3. Transitions

| Transition | Use it when | Storyboard |
|------------|-------------|------------|
| Crossfade (300–500 ms) | Time passes between the two shots | `transition_in: crossfade` |
| Dip to brand colour | At most once a video, before the closing card | `transition_in: dip` |

Hard cuts stay the default. A transition is a choice with a reason, not decoration.

## 4. Rhythm

1. **Hook.** The first 1 to 2 seconds show the most striking image the video has and something moving. This is DESIGN_RULES.md rule 8 applied to timing.
2. **A visual change every 2 to 4 seconds** in videos under 60 seconds: a cut, a text card, a punch-in or a clear movement (*starting value*).
3. **Varied shot lengths.** No more than three shots in a row of the same length (within 0.3 s).
4. **Slower where it matters.** The key moment (the reveal, the price, the result) holds at least twice as long as the median shot.
5. **Cuts on beats.** With music, a shot marked `on_beat: true` starts on the nearest beat, found in the track by aubio. The cut moves only if a beat is within 0.25 s; the shot before it gets longer or shorter to make room, and for a crossfade the middle of the mix lands on the beat. Not every cut: a cut on every beat becomes a metronome.

## 5. Speed and Movement

| Effect | Rule | Storyboard |
|--------|------|------------|
| Speed ramp | Ease into and out of a speed-up over 0.3–0.8 s instead of jumping, so a timelapse starts and ends smoothly. The speed changes in 5 even steps on a ratio scale (for 5×: 1.31, 1.71, 2.24, 2.92, 3.82×); the eased parts play slower, so the shot gets longer | `speed_ramp: {in: 0.5, out: 0.5}` (seconds of easing) |
| Punch-in | A 1.10–1.25× zoom on a key moment, held at least 1 s. At most one per 15 seconds, never on two cuts in a row. It is an instant jump in and back out, like a cut to a closer shot, not a slow zoom | `punch_in: {at: "00:01.200", scale: 1.15, hold: 1.0}` |
| Stabilisation | Handheld shots that shake, never shots where the camera moves on purpose. Done on the original frames, before any speed change. The correction may move the picture at most 5% of its height each way, and a fixed 10% zoom hides the edges, so the crop never passes 10% | `stabilise: true` |

## 6. Colour

1. **Match first.** Shots from different rooms and times are brought to the same exposure and white balance, so a cut does not jump in colour. `match_to: <clip id>` names the reference clip, for the whole video or for one shot. Only neutral areas are measured (near-white and grey pixels, not in shadow), so a product's own colour is never counted as a colour cast. The change is capped at ±25 brightness points and ±6 white-balance points (0–255 scale).
2. **Then the brand look.** One gentle grade per brand, the same in every video, applied after matching. `look: brand` at the video level; the grade lives in the brand's YAML file. Saturation is never raised above 1.10.
3. Never so strong that the product's real colour changes: a buyer must get the colour they saw.

## 7. Sound

1. **Voice clean-up**, in this order: cut rumble below 80 Hz, reduce steady noise, shape with EQ, then compress gently (about 3 : 1) so quiet and loud words sit closer together (*starting values*). `audio.voice: clean`.
2. **Room tone.** Gaps opened by J-cuts, L-cuts or trimmed silence are filled with the room's own quiet sound, never digital silence. `audio.room_tone: true`.
3. **Music** is a track we hold a licence for, kept in the video's `music/` folder and logged in `publish.yaml` before the full render. For posts that sell, Pixabay Music: commercial use without credit; avoid tracks whose page mentions Content ID. On a personal account TikTok's general library is not cleared for business posts, but its Commercial Sounds are, trending ones included; their licence covers TikTok only, so they are added in the app and cannot be mixed, measured or cut to. The route is chosen per video (decision MU4): a Commercial Sound when one that fits is trending in Nigeria (`audio.music: in-app`), otherwise a Pixabay track (`audio.music: {file, start, level_db}`).
4. **Music ducked under speech** by 10 to 15 dB while someone speaks, rising again in pauses. `audio.music.duck: true`.
5. **Sound effects** are subtle and licensed: felt more than heard, each logged in `publish.yaml` like music. `audio.sfx`. A whoosh on every cut is banned (DESIGN_RULES.md rule 10).
6. Then loudness, as PLATFORMS.md says.

## 8. Captions

1. Built from a corrected Whisper transcript (DESIGN_RULES.md section 2).
2. Two modes: `captions: sentence` (the default) and `captions: word`, where one to three words show at a time, timed from Whisper's word timings. Word-by-word is used only when the style asks for it.

## 9. Review Passes

Before a draft goes for approval, it is watched three ways. The brief has these as a checklist.

| Watch | Question |
|-------|----------|
| Muted | Does it make sense with no sound? Many people watch muted. |
| First 3 seconds | Would someone scrolling stop? |
| Full speed, start to end | Where does it drag? Every shot that feels long is shortened or cut. |

Then you watch the draft. The approval gate stays: no full render until the storyboard is approved.
