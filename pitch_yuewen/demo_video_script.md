# Dicefolio — screen-recording script, 60 to 75 seconds
### Private demo for Yuewen · recorded in the browser build at creatureofnight.online

**Purpose:** prove in one unbroken take that the game resolves player intent mechanically, remembers it, and keeps canon. No cuts, no editing and no voice-over needed. The interface carries the story.

**What is being filmed:** the browser version, opened through a private demo link in a normal desktop browser (Chrome or Edge) with no Telegram account. The whole point of this recording is that the product runs in a browser tab — that is the first thing the viewer must see.

**Before recording (do not film this part):**
- Issue a fresh token: `python create_demo_token.py --label "Yuewen Zhao" --hours 72 --turns 25`. The link contains `?demo_token=…&lang=en`, so the interface comes up in English by default.
- Open the link in a **clean browser profile** (no extensions, no bookmarks bar) and **start from a freshly issued token**, so character creation is visible.
- Window at **1280×720 or larger**. Hide browser chrome as far as practical, but keep the address bar visible in at least one frame early on — it is the evidence that this is a web page (the URL may be blurred to `creatureofnight.online` before sending).
- Disable notification toasts, OS pop-ups and any messaging-app overlays.
- Keep the default `canon` mode. Do not switch combat to the playful sandbox mode.
- The demo account is isolated and the shop and developer panels are hidden in demo sessions, so nothing commercial appears in frame.
- Watermark the final file with the recipient's name and a "private, not for distribution" line before sending.

---

## The shot list

| Time | On screen | Action | Why this beat earns its seconds |
|---|---|---|---|
| 00:00–00:06 | Browser window, English UI, game loading | Let the page settle: header vitals (HP, Sanity, Digestion, Turns, Fate), then the empty history pane. | Establishes a browser-based product with a live backend, not a bot chat. |
| 00:06–00:22 | Character creation, step 1 | Pick a Pathway from the grid. Descend into the detail panel and read the Sequence 9 core ability. | Shows the depth of the character system in one screen. |
| 00:22–00:34 | Character creation, steps 2–4 | Pick a Background, a starting Region, then accept the point-buy spread. Point at the remaining-points counter. | Proves the build is a real tabletop character sheet, not a name-and-go chatbot. |
| 00:34–00:40 | Character creation, step 6 | Type a name. Optionally drop one line of backstory. Submit the ritual. | Breathe. One beat of silence before the scene. |
| 00:40–00:52 | First scene, prose streaming in | Let the opening paragraph land. Point at the status strip: chapter, arc, location, Sequence, HP, Sanity, Digestion. | The status strip is the proof of statefulness. Hold on it a full two seconds. |
| 00:52–00:56 | Action buttons appear | Do not press one. | Sets up the contrast that follows. |
| 00:56–01:08 | Free-text field, bottom of the feed | Type a specific, slightly reckless action at normal speed, e.g. *"I press the sceptical inspector about the missing shadow and watch his hands, not his face."* Send it. | Free-form input is the product's whole promise. Type it, do not paste. |
| 01:08–01:18 | Live d20 roll on the Canvas | The die spins and lands on the Canvas: natural roll, modifier breakdown, difficulty class, total, verdict. | The single most important second of the recording: the game, not the model, decides. |
| 01:18–01:26 | Narrated outcome | The scene answers the roll. Scroll to show the passive skill line firing in place — a standalone bracketed line such as `[Insight — Passive]:` followed by the character's inner voice on a real clue. | Proves the system watches the fiction, not just answers it. |
| 01:26–01:34 | Journal and inventory | Open the case journal: clue collected, NPC met, case line updated. Then the inventory: the item the scene actually gave. | Closes the loop: an action changed persistent state. |
| 01:34–01:40 | Back to the story, full screen | Hold. End card fades in. | Let the viewer sit with it. |

---

## The end card (last 3–4 seconds)

Centred, small, no animation:

> **Lord of the Mysteries: AI Text RPG**
> Private demonstration for Yuewen. Not for distribution.
> Maxim Trynov, Independent Developer · creatureofnight.online

---

## Spoken lines, if you narrate

Record these on a second track and mix low under the interface; do not talk over the dice roll.

- **(0:00)** "This is a live session in a browser tab. No client, no Telegram account, nothing staged."
- **(0:40)** "The Game Master is a language model. The rules are not."
- **(1:08)** "That roll was computed in code, on a Canvas, before the model saw it. The model now has to describe the consequence it was handed. It cannot decide the outcome."
- **(1:26)** "The clue, the NPC and the case line are all persisted. The next session starts from here."

---

## Delivery notes

- **Length:** 60–90 seconds. If the take runs long, re-record rather than speed up the footage; time-lapse reads as concealment.
- **Format:** MP4, H.264, 1080p, under 40 MB, so it survives an email attachment and a WeChat transfer.
- **Naming:** `LotM_AI_RPG_private_demo_Yuewen_<YYYY-MM-DD>.mp4`.
- **Watermark:** recipient name, bottom-left, 40% opacity, present for the full duration.
- **Cover note:** send it with the email in `email_to_yuewen.md`, not as a cold attachment. Include the demo link in the same message, and tell the recipient it expires in 72 hours or 25 turns.
- **No public link.** Do not upload to YouTube, Vimeo, Streamable or a public cloud folder. A password-protected transfer or a direct attachment only.
- **One take.** A recording that shows a roll failing is stronger than one where everything succeeds. If the d20 comes up low, keep it. Failure is the feature.
