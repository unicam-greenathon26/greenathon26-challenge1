# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- **Adult visitors** to Camerino (Marche, Italy), on foot in the historic centre, phone in hand. They say where they are (free text and/or GPS) and want the story of the place in front of them, then ask follow-up questions.
- **Kids aged 6–10 visiting with a parent.** The kid looks and taps; the parent often types. Few words, large tap targets, playful.

## Product Purpose
Turn "where am I in Camerino?" into a scroll-story page: an image of the place plus three cards (its story, what to see, what to do), then a new section for every question asked. Success: the visitor gets a trustworthy story of the exact spot in seconds and keeps asking.

## Positioning
Every fact comes only from pages an admin crawled and verified (RAG over pgvector). Each card cites its sources; when the archive has nothing, the app says so instead of inventing. OpenStreetMap nearby places are shown separately from historical facts.

## Operating Context
Hackathon prototype, runs locally. Outdoors, in daylight, standing in a square or in front of a monument. Kids mode adds simpler texts, missions and a stamp collection (localStorage).

## Capabilities and Constraints
- Two modes, `adult` and `kids`, held in the store and sent to the API; a Kids switch on the homepage (also `?mode=kids`). Kids mode lives inside the same design: missions and stamps are added, there is no separate kids homepage.
- Start needs text or GPS coordinates. Geolocation can be denied.
- UI copy in English.
- Vue 3 + Tailwind v4 SPA (existing codebase).

## Brand commitment
A clean, modern app UI played straight, in the class of Apple Maps/Guides, Airbnb and Perplexity/Arc Search (user decision, 2026-12-03). No decorative metaphor: the earlier maiolica-plate world was rejected as meaningless.

## Evidence on Hand
- Crawled sources: corsaallaspada.it, comune.camerino.mc.it, turismo.comune.camerino.mc.it, italia.it (see DEMO.md). Images are the publishers'; always credit the source domain.
- Real place names: Rocca Borgesca, Rocca Varano, Piazza Cavour, Corsa alla Spada, the da Varano family.
- No testimonials, user counts or ratings exist: never invent them.

## Product Principles
1. Verified or silent: never imply knowledge the archive doesn't have.
2. The place leads: the visitor's spot is the subject, the interface recedes.
3. One action to start: say where you are.
4. Kids get wonder, not dumbed-down facts.
