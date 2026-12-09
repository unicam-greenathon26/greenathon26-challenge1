---
name: Camerino Story
description: A place card that answers with receipts, for visitors on foot in Camerino.
colors:
  ink: "#121614"
  ink-2: "#3f4642"
  ink-3: "#66706b"
  line: "#e4e6e3"
  well: "#f4f5f4"
  well-2: "#eceeec"
  paper: "#ffffff"
  brand: "#0e7a55"
  brand-strong: "#0a5f42"
  brand-soft: "#e5f3ed"
  brand-ink: "#0b4a35"
  sun: "#f2b01e"
  sun-soft: "#fdf3d6"
  sun-ink: "#6b4a00"
  danger: "#b3261e"
typography:
  display:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "clamp(2.25rem, 7vw, 3.5rem)"
    fontWeight: 700
    lineHeight: 1.02
    letterSpacing: "-0.035em"
    fontFeature: "'ss01', 'cv11'"
  headline:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(1.875rem, 5vw, 2.5rem)"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "-0.03em"
  headline-question:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(1.5rem, 4vw, 1.875rem)"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.375
    letterSpacing: "-0.015em"
  body:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.6
  body-sm:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.375
  label:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.4
  caption:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: 1.4
rounded:
  md: "6px"
  xl: "12px"
  2xl: "16px"
  mission: "22px"
  photo: "24px"
  sheet: "28px"
  full: "9999px"
spacing:
  gutter: "20px"
  gutter-sm: "32px"
  block: "28px"
  section: "64px"
  rail-col: "400px"
  container: "1200px"
components:
  button-primary:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.paper}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.xl}"
    height: "40px"
    padding: "0 16px"
  button-primary-hover:
    backgroundColor: "{colors.brand-strong}"
  button-primary-disabled:
    backgroundColor: "{colors.well-2}"
    textColor: "{colors.ink-3}"
  button-action-tile:
    backgroundColor: "{colors.well}"
    textColor: "{colors.brand-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.2xl}"
    padding: "10px 0"
  button-action-tile-hover:
    backgroundColor: "{colors.well-2}"
  button-pill:
    backgroundColor: "{colors.well}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.full}"
    height: "40px"
    padding: "0 12px"
  input-search:
    backgroundColor: "{colors.well}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.2xl}"
    height: "56px"
  input-composer:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.full}"
    height: "56px"
  citation-pill:
    backgroundColor: "{colors.brand-soft}"
    textColor: "{colors.brand-ink}"
    typography: "{typography.caption}"
    rounded: "{rounded.full}"
    height: "22px"
    width: "22px"
  citation-pill-active:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.paper}"
  icon-tile:
    backgroundColor: "{colors.well}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.xl}"
    size: "40px"
  source-card:
    backgroundColor: "{colors.well}"
    textColor: "{colors.ink}"
    rounded: "{rounded.2xl}"
    padding: "14px"
    width: "220px"
  source-card-active:
    backgroundColor: "{colors.brand-soft}"
  trust-note:
    backgroundColor: "{colors.brand-soft}"
    textColor: "{colors.brand-ink}"
    rounded: "{rounded.2xl}"
    padding: "12px 14px"
  mission-card:
    backgroundColor: "{colors.sun-soft}"
    textColor: "{colors.ink}"
    rounded: "{rounded.mission}"
    padding: "16px"
  kids-chip:
    backgroundColor: "{colors.sun-soft}"
    textColor: "{colors.sun-ink}"
    typography: "{typography.caption}"
    rounded: "{rounded.full}"
    padding: "4px 10px"
---

# Design System: Camerino Story

## Overview

**Creative North Star: "The Place Sheet With Receipts"**

A clean, modern app played straight: an Apple-Maps-style place sheet (photo, name, address, three actions) fused with a Perplexity-style answer thread (question, sourced paragraphs, numbered citation pills, a sources rail, related questions). The place leads and the interface recedes. White ground, cool stone wells and hairlines, one committed green, Geist at app scale with bold, tightly tracked titles.

Density is phone-first and generous: 17px body, 40px icon tiles, 56px input fields, everything thumb-sized for someone standing in a square in daylight. Depth comes from tonal wells, not shadows; the only lifted things are the layers that float over content (composer, tooltip, toast, header once scrolled). There is no metaphor and no ornament: the earlier maiolica-plate world was rejected, and the system refuses decorative devices that do not carry information.

Kids mode is the same world with one added voice: a warm sun yellow that marks missions, the Kids switch and stamps. It never gets its own homepage or its own typography.

**Key Characteristics:**
- White paper, cool stone neutrals, one green accent for actions, citations and selection.
- Geist Variable throughout; bold titles with negative tracking, regular body at 17px / 1.6.
- Tonal wells instead of borders and shadows; hairlines only for list dividers and section breaks.
- Soft, large radii (12–28px) and full pills; photos at 24px.
- Hand-drawn 24-grid line icons at 1.75 stroke, round caps.
- Every answer paragraph carries numbered citation pills linked to a sources rail.

## Colors

A near-monochrome stone palette with one committed green; sun yellow exists only for kids-mode signals.

### Primary
- **Camerino Green** (brand): the single action and trust color. Primary buttons (Start, Directions, Send), the location button disc, the active citation pill, the verified-shield icon, the focus ring, text caret and native accent-color.
- **Deep Green** (brand-strong): hover state of every filled green control. Never used at rest.
- **Mint Wash** (brand-soft): resting citation pills, the "Written from N verified pages" trust note, the active source card, kids stamps. The quiet green that says "sourced".
- **Forest Ink** (brand-ink): text on brand-soft and on well action tiles; secondary actions ("New place", Share, Ask) and the Thinking status line.

### Secondary
- **Sun Yellow** (sun): kids-mode only. The on-state of the Kids switch track, the mission icon tile, filled mission stars.
- **Sun Wash** (sun-soft) and **Sun Ink** (sun-ink): the mission card surface, the Kids switch on-state and the "Kids" chip in the story header.

### Neutral
- **Ink** (ink): titles and primary text; also the dark floating layers (tooltip, toast) and the kids "I did it!" button.
- **Slate Ink** (ink-2): answer body copy and resting icon color inside tiles.
- **Stone Ink** (ink-3): metadata, addresses, list labels, placeholders, trailing chevrons.
- **Hairline** (line): list dividers, section breaks, composer border, the scrolled header's bottom edge.
- **Stone Well** (well): the default filled surface: icon tiles, search field, action tiles, source cards, pills, photo placeholders.
- **Deep Well** (well-2): hover state of well surfaces, disabled filled buttons, shimmer highlight.
- **Paper** (paper): the page ground and the composer.
- **Signal Red** (danger): inline geolocation error text only.

### Named Rules
**The One Green Rule.** Green is the only accent in adult mode and it means one of three things: act, cite, or selected. Do not use it decoratively, and do not introduce a second accent outside kids mode.

**The Sun Is For Kids Rule.** Sun yellow appears only on kids-mode elements (switch on-state, missions, stamps' stars, Kids chip). If an adult surface needs warmth, it does not get it from sun.

**The Neutral Tile Rule.** Content-type icon tiles (answer blocks, popular spots, nearby places) sit on Stone Well with Slate Ink icons. Kind is told by the icon and the title, never by a color per kind.

## Typography

**Display Font:** Geist Variable (with ui-sans-serif, system-ui, -apple-system, Segoe UI)
**Body Font:** Geist Variable, same stack
**Label/Mono Font:** none distinct; numbers in pills, distances and dates use tabular figures.

**Character:** One neo-grotesk at app scale, with stylistic sets ss01 and cv11 on. Titles go bold and tight; body stays regular and roomy, so the hierarchy is carried by weight and size rather than by a second family.

### Hierarchy
- **Display** (700, clamp(2.25rem, 7vw, 3.5rem), 1.02, -0.035em): the home question only ("Where are you?").
- **Headline** (700, clamp(1.875rem, 5vw, 2.5rem), 1.05, -0.03em): the place name under the photo.
- **Headline, question** (700, clamp(1.5rem, 4vw, 1.875rem), 1.25, -0.025em): each asked question heading its answer section.
- **Section title** (700, 19–22px, -0.02em): "Nearby", the stamps sheet title.
- **Title** (600, 18px, 1.375, -0.015em): answer block titles and mission text.
- **Body** (400, 17px, 1.6, max 65ch): answer paragraphs, home intro (relaxed), input text.
- **List item** (600, 15–16px): popular spots, nearby names, suggested questions (500).
- **Body small** (400, 14–15px): sub-lines, trust notes, toasts.
- **Label** (600, 13px, ink-3, sentence case): list headings such as "Popular spots", "Sources", "Ask next"; action tile labels.
- **Caption** (500–600, 11–12px): citation numbers, photo credits, the Kids chip.

### Named Rules
**The Weight Not Case Rule.** Hierarchy comes from weight, size and tracking. Labels stay sentence case at 13px semibold in Stone Ink; no uppercase, letter-spaced eyebrows above titles.

**The Tabular Numbers Rule.** Any number that sits in a pill or column (citation numbers, stamp counts, distances, dates) uses tabular figures.

## Layout

Phone-first single column with a 20px gutter (32px from 640px). Content caps at a 1200px container.

- **Home:** photo first. A full-width aerial photo of Camerino (24px radius, 28px from 640px, at least 480px tall) carries the headline, the question field and the location toggle in white on a dark bottom scrim. Below it: the "What can I do here?" pill, then "Start with a place", a grid of real places as 4:5 photo cards (2 columns on phones, 4 from 1024px), each with its name and the question it asks; one photo-credit line under the grid.
- **Story:** on mobile the place card, then nearby, then the answer thread. From 1024px a 400px sticky left column (place card + nearby, pinned 76px from the top) beside a fluid answer column, 56px gap.
- **Rhythm:** answer sections are 64px apart and separated by a hairline with 48px top padding; answer blocks inside a section are 28px apart; supporting groups (sources rail, mission, Ask next) sit 32–36px below the blocks.
- **Bleed:** the first place photo bleeds edge to edge on mobile and becomes a rounded 24px frame from 640px.
- **Rails:** the sources rail scrolls horizontally with hidden scrollbar and proximity snap, bleeding to the screen edge on mobile.
- **Fixed chrome:** a 60px sticky header that turns translucent with a hairline after 280px of scroll, and the composer pinned to the bottom over a paper fade, respecting the safe-area inset.

## Elevation & Depth

Flat at rest, built from tonal layers: Paper ground, Stone Well surfaces, Deep Well on hover, Mint Wash for sourced or selected states. Shadows are soft, negative-spread and offset downward, and they appear only on layers that float over content.

### Shadow Vocabulary
- **Composer float** (`box-shadow: 0 8px 28px -10px rgb(18 22 20 / 0.28)`): the bottom ask bar at rest.
- **Composer focus glow** (`box-shadow: 0 8px 28px -10px rgb(14 122 85 / 0.45)`): the same bar with focus inside; the search field uses the smaller `0 6px 20px -8px rgb(14 122 85 / 0.35)`.
- **Dark float** (`box-shadow: 0 12px 32px -10px rgb(0 0 0 / 0.45)`): toasts and error banners; tooltips use `0 10px 30px -8px rgb(0 0 0 / 0.4)`.
- **Header hairline** (`box-shadow: 0 1px 0 var(--color-line)`): the scrolled sticky header, paired with a 90% paper backdrop blur.
- **Thumb** (`box-shadow: 0 1px 3px rgb(0 0 0 / 0.25)`): the switch knob only.

### Named Rules
**The Float-Only Shadow Rule.** If it scrolls with the content, it has no shadow; depth comes from the well. Shadows belong to the composer, toasts, tooltips, the scrolled header and the switch knob.

## Shapes

Soft and rounded, never sharp. Small controls and tiles at 12px; fields, action tiles, source cards and notes at 16px; the mission card at 22px; photos at 24px; the home hero photo and the stamps sheet at 28px. Anything that reads as a chip, toggle, count or the composer is a full pill. Borders are rare: a 1px hairline on the composer and list dividers, and a 2px dashed border used only for stamps (a perforation, the stamp's own material). Images are always clipped to their frame with object-cover over a Stone Well placeholder.

## Components

### Buttons
- **Shape:** gently rounded (12px) for inline submit, 16px for action tiles, full pill for header controls and icon discs.
- **Primary:** Camerino Green fill, white 15px semibold text, 40px tall, 16px horizontal padding. Hover goes to Deep Green; disabled drops to Deep Well with Stone Ink text.
- **Action tiles:** the Directions / Share / Ask row under the place name: equal-width tiles stacking a 20px icon over a 13px semibold label. Directions is green-filled; Share and Ask are Stone Well with Forest Ink.
- **Pill controls:** "New place" (ghost, Forest Ink, well on hover), stamps count and close buttons (Stone Well, Deep Well on hover), 36–40px tall.
- **Focus:** a 2px Camerino Green outline with 2px offset on every focusable element.

### Chips
- **Citation pill:** 22px round, 12px semibold tabular number. Rests in Mint Wash with Forest Ink, hover a slightly deeper mint, active solid Camerino Green with white. On hover-capable devices a dark Ink tooltip names the source title and domain.
- **Photo credit chip:** full pill, black at 40% with backdrop blur, 12px white text and an external-link icon, pinned 12px from the photo's bottom-left. Always present when a photo is shown.
- **Kids chip:** Sun Wash pill with Sun Ink 12px semibold text.

### Cards / Containers
- **Corner Style:** 16px for source cards and notes, 22px for missions, 24px for photos.
- **Background:** Stone Well by default; Mint Wash for trust notes and the active source; Sun Wash for missions.
- **Shadow Strategy:** none; see the Float-Only Shadow Rule.
- **Border:** none, except the 2px ring of Camerino Green on the active source card.
- **Internal Padding:** 12–16px (14px on source cards and trust notes).

### Inputs / Fields
- **Search field (home):** 56px tall, 16px radius, Paper fill on the hero photo with the composer float shadow and an inline green Ask button. On focus it gains a 2px green ring.
- **Composer (story):** 56px full pill, Paper fill, 1px hairline, floating shadow, a 40px round green send button with an up arrow. On focus the border turns green and the shadow tints green. While a question is pending the send button shows a spinner.
- **Error:** inline 14px Signal Red text below the control; transient errors go to the dark toast with a "Try again" action.

### Navigation
- **Home header:** 64–80px tall; the green pin favicon mark plus "Camerino Story" in 17px semibold, with the stamps pill and Kids switch on the right.
- **Story header:** 60px sticky; "New place" with a chevron on the left, the place name fading in at the centre after scroll, the Kids chip and stamps pill on the right.

### Lists
Rows of a 40px icon tile (or 36px round tile for nearby), a 15–16px semibold name over a 13–14px Stone Ink sub-line, and a trailing chevron, distance or plus. Rows divide with hairlines and wash to Stone Well on hover. "Ask next" rows end in a green plus that rotates 90° on hover.

### Answer Block (signature)
A 40px neutral icon tile (Stone Well, Slate Ink icon by content kind) beside an 18px semibold title and a 17px / 1.6 Slate Ink paragraph capped at 65ch, with citation pills inline at the end. Below the blocks, the **sources rail**: 220px Stone Well cards numbered to match. Tapping a pill lights its card (Mint Wash plus a 2px green ring and a green number), scrolls it into view, and fades after 2.6s.

### Kids Switch
A 40px pill: kids icon, "Kids", and a 40×24px track whose white thumb slides 16px on the expo ease. Off: Stone Well with a grey track. On: Sun Wash, Sun Ink text, Sun Yellow track.

### Mission Card and Stamps
The mission card is a Sun Wash 22px container with a Sun Yellow icon tile, the mission in 18px semibold, and a full-width 48px Ink button ("I did it!") that becomes a Paper button with green text when complete. The stamps sheet is a native dialog rising from the bottom on mobile (28px top corners, grab handle) and centred at 520px on larger screens, over a 40% ink backdrop; stamps are square Mint Wash tiles with a dashed green border.

### Motion
New sections rise in (14px up, 4px blur, 0.7s, ease-out-expo `cubic-bezier(0.16, 1, 0.3, 1)`). Loading uses a gray shimmer skeleton shaped like the real layout, plus a one-line status that steps through what the system is doing. Photos fade in once loaded. Everything collapses to instant under reduced motion.

## Do's and Don'ts

### Do:
- **Do** keep Camerino Green for act, cite and selected only; hover filled green to Deep Green.
- **Do** put every factual paragraph's citation pills inline at its end, with a numbered sources rail below the section.
- **Do** credit every photo with a blurred black pill naming the source domain and linking to the page.
- **Do** build depth from Stone Well and Deep Well; reserve shadows for floating layers.
- **Do** use the hand-drawn 24-grid icon set at 1.75 stroke (2.2 for small emphatic glyphs like send and check) inside 40px tiles or inline at 16–20px.
- **Do** keep tap targets at 40px or more and inputs at 56px.
- **Do** say plainly when no verified page covers a spot, in a Stone Well note with an info icon, instead of filling the space.

### Don't:
- **Don't** give answer blocks or list rows a color per content kind; tiles stay neutral.
- **Don't** use sun yellow outside kids-mode elements, or add a second accent to adult surfaces.
- **Don't** add uppercase, letter-spaced eyebrows or kickers above titles; labels are 13px semibold sentence case.
- **Don't** put shadows or borders on in-flow cards.
- **Don't** introduce a second typeface or a decorative metaphor (the maiolica-plate world was rejected).
- **Don't** use emoji or icon-font glyphs in place of the line icons.
