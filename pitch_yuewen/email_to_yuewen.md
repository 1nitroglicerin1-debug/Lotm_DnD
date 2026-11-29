# Dicefolio — email to Yuewen: pilot licence request

**To:** zhaolei@yuewen.com
**From:** Maxim Trynov, Independent Developer
**Attachment policy:** no attachment on first contact; the video and the demo link are shared privately on request only.

---

## Subject line variants

**A (direct, rights-first):**
`Non-exclusive pilot licence request: AI text RPG adaptation of Lord of the Mysteries`

**B (product-first):**
`A playable, rules-driven AI Game Master for Lord of the Mysteries (private demo on request)`

**C (platform-first):**
`Browser-based interactive fiction pilot for Lord of the Mysteries, English and Russian`

> Recommended: **A**. It states the legal ask in the first line, so the reader knows within two seconds that this is a licensing conversation and not a fan-project notification.

---

## Email body

Dear Mr. Zhao,

My name is Maxim Trynov and I am an independent developer building rule-driven interactive fiction. I have built a playable AI text RPG in the Lord of the Mysteries universe and I would like to license it properly before taking it any further publicly. This email is a request for a non-exclusive pilot licence, not a claim of any rights.

**What exists today.** A working vertical slice, not a mock-up. The primary product is a browser-based web RPG: the player opens a URL on a desktop or mobile browser, creates a character and plays a live session with an AI Game Master. There is no client to install, and English is the default interface language. A companion Telegram Mini App with a bot runs on the same backend and the same game engine, as an additional channel for community and social play. The two front ends are designed to share a unified engine and campaign infrastructure.

It plays like a tabletop session rather than a chatbot: 22 Pathways, 10 Sequences from 9 to 0, point-buy character creation, a deterministic d20 layer that resolves every check, potion digestion through the Acting Method, Sealed Artifacts with real curses and drawbacks, tactical one-on-one combat, and a three-layer memory that keeps a chronicle of clues, NPCs and long-running consequences across sessions. The AI narrates; it never decides outcomes. Dice, statistics and inventory are handled by deterministic code, which is what keeps the world coherent over dozens of sessions instead of drifting after ten messages.

**Why this is built for adaptation.** The engine is world-agnostic by design. Canon is a data pack, not hard-coded strings: pathways, sequences, artefacts, locations, tone prompts and terminology are separated from the game logic into a swappable module. Onboarding a different IP is therefore a content task rather than an engineering rewrite. The build is ready in English and Russian today. A Chinese-language pack is not started; I would treat it as a later stage, only with your participation and editorial control over the wording.

**The commercial proposal.** A 90-day non-exclusive pilot covering English-language distribution, with the option to extend to Russian and to other languages if the pilot works. No minimum guarantee and no upfront fee. I am asking for permission, not for capital. In exchange I propose a revenue share on net revenue after platform fees, and I would rather agree the exact commercial terms in conversation than dictate a split in a first email.

On editorial control: every piece of user-facing copy and every system prompt is text I write and can submit for review. I am prepared to agree a review process with you before any public release, and to make no world text live without your sign-off. All characters, place names, terminology and story content remain yours. If the pilot does not work for you, the licence simply lapses and the build comes down; nothing about it is destructive to the IP.

**What I am asking for.** Thirty minutes with you or the colleague who handles interactive licensing, and permission to send two private items beforehand:

- a **90-second screen recording** of an actual browser session (character creation, opening scene, a free-text action resolved by a live d20 roll, a passive skill firing, journal and inventory updating);
- a **private demo link** — a single token, valid for 72 hours and capped at 25 AI turns, that opens an isolated demo account in a normal browser with no Telegram account required.

Neither item is published, indexed or linked from any public page, and the recording is watermarked with the recipient's name. I will not share either one with anyone else without your written consent. The demo token can be revoked at any moment.

I understand this is an unsolicited approach and that licensing decisions move slowly. If the answer is no, or if the rightsholder for interactive adaptation sits elsewhere in the group, I would be grateful for a one-line pointer in the right direction. I would rather ask once and be told than guess.

Thank you for your time.

Kind regards,
Maxim Trynov
Independent Developer
creatureofnight.online · reply to this address

---

## Notes before sending

- **Send from a domain mailbox tied to the product site**, not a throwaway free address. First contact from a disposable mailbox reads as a fan project.
- **Do not attach the deck.** Offer it. The body already contains the pitch; the deck is the reward for a reply.
- **Keep the video and the demo link private.** A public link to a playable Lord of the Mysteries product is the single fastest way to turn a licensing conversation into a takedown conversation.
- **Issue the demo token per recipient** with `python create_demo_token.py --label "<name>" --hours 72 --turns 25`, and revoke it when the window closes.
- **Follow up once**, after 10 working days, replying in the same thread with one new fact (for example the current state of the automated test suite or a fresh recording). Do not follow up twice.
- **Have the fallback ready.** If interactive rights are held elsewhere, the same email works with the rights-holder named in the reply; only the first paragraph changes.
