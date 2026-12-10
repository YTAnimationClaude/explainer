# Channel kit

## Name
**Mud & Genius** — handle `@mudandgenius` (not checked for availability; fallbacks: `@mudgenius`, `@mudandgeniustv`)

Why: the channel is about clever systems built from simple things, by people, animals and nature. The name says that in two words and is easy to say out loud.

## Tagline
simple stuff, clever systems

## Description (About)
Mud, water, shade, time. People and animals have built astonishing systems out of almost nothing.

Mud & Genius shows you how, one problem at a time: a simple start, a problem, a fix, another problem, until the whole clever system is standing in front of you.

Animated cutaway explainers on ancient engineering, animal builders and low-tech ideas that still work. About two minutes each.

## Art
- Profile picture: `channel/avatar.png` (800×800; a light bulb growing out of mud bricks, with a sprout for a filament). YouTube shows it as a circle.
- Banner: `channel/banner.png` (2560×1440). One image for every screen: TVs show all of it, desktop shows the middle strip, phones show only the centre 1546×423. The name, tagline and bulb sit inside that centre area. `channel/banner-on-devices.png` shows the three crops.
- Both are drawn in `channel/art.js` and rendered from `channel/avatar.html` / `channel/banner.html`, so the name or tagline can be changed in one line:

```bash
node tools/render.mjs x --page channel/avatar.html --size 800x800 --name channel/avatar.png
```

```bash
node tools/render.mjs x --page channel/banner.html --size 2560x1440 --name channel/banner.png
```

## Look
- Ink `#33261c`, mud `#b9794a`, deep mud `#6f4226`, bulb yellow `#ffe27a`, cream `#fff0cf`, sprout green `#7cc05c`
- Fonts: Fredoka Bold (titles), Poppins SemiBold (captions) — both open licence

## Channel settings
- Category: Education. Made for kids: **No** (general audience).
- Keywords: how it works, cutaway, explained, engineering, ancient technology, animals, low tech, science shorts, diorama

## Per-video template
- **Title:** 2–5 words, a promise or a paradox ("Free Ice in the Desert"). No clickbait the video doesn't pay off.
- **Description:** one line restating the hook + `#shorts #howitworks #cutaway`
- **Pinned comment:** the one fact people will argue about, with the source.
- **Thumbnail:** Shorts use a frame picked from the video at upload; there is no separate image per screen.
- Note: videos up to 3 minutes count as Shorts when vertical, so 1:00–2:30 is fine.

## Episode 1 upload text
- Title: **Free Ice in the Desert**
- Description: How people in ancient Persia made and stored ice in the desert with mud, shade and a clear night sky — no power needed. #shorts #howitworks #cutaway
- Pinned comment: This is a yakhchāl. They were in use by about 400 BC; the mortar is called sarooj (sand, clay, lime, ash, egg whites, goat hair), and the water came through qanats. (Facts not yet source-checked — check before posting.)
