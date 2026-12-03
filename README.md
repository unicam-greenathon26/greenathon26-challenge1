# Corsa alla Spada e Palio — AI Heritage Archive & Youth Discovery

**Greenathon Twenty26 · University of Camerino (UNICAM) · KreativEU**  
**Track:** Challenge 01 — *AI for Cultural Heritage Discovery and Archiving*

An evidence-grounded cultural heritage web platform built by a 6-person multidisciplinary team (Humanities, Linguistics, and Computer Engineering) to help young people, UNICAM students, and visitors discover, verify, and pass forward Camerino's **Corsa alla Spada e Palio** without blurring documented medieval history with post-1982 re-enactment or AI speculation.

---

## Core Architecture & Features

### 1. Real-Photo 3D Storytelling Landing Page (`http://127.0.0.1:7426`)
* **Evidence-Faithful 3D Depth Scenes:** Built from real organizer photographs and 2025/2026 festival film frames rendered as `.sog` 3D Gaussian splats (`frontend/vendor/splat/spark.module.js` + Three.js). AI computes subtle parallax depth from each single image—**nothing invented is added to the picture**.
* **Bilingual Experience (EN / IT):** Full English and Italian toggle across all narrative slides, photo galleries, and archival source drawers.
* **Inline Source Verification:** Every slide exposes clickable **Facts and sources** and **Real photos** modals alongside an inline **Ask the Archive** Q&A widget relayed to the backend on port `8000`.

### 2. Grounded Gemini RAG, AI Quiz Bank & Jury Dashboard (`http://127.0.0.1:8000`)
* **Sentence-Verified RAG Engine (`POST /api/ask`):** Uses Google Gemini Flash (with automatic `v1beta/models` discovery so endpoints never 404) grounded strictly in Camerino's verified dossier, plus a keyword-aware local archive fallback so live demos remain functional offline.
* **Three-Tier Epistemic Labeling:** Every AI claim is tagged explicitly:
  * **Supported (Green):** Explicitly attested in primary or official institutional sources.
  * **Uncertain (Orange):** Source gaps, partial evidence, or modern re-enactment distinctions (e.g., 2020 dashes in the *Albo d'oro*, or modern 1982 route vs. medieval layout).
  * **Not established (Red):** Not present in the verified archive (without claiming it is false).
* **Youth "Source or Spectacle?" AI Quiz Bank (`quiz_bank.json`):** Pre-seeded with verified archival questions and equipped with a **"Generate 3 New AI Questions"** button (`POST /api/quiz/generate`) that appends non-duplicate Gemini-generated questions to local storage.
* **Non-Blocking Quick Profile & Authentic Points:** Optional 5-second anonymized profile (`Nickname`, `Local / Student / Visitor`, `Age Group`, and optional `Terziere`—automatically skipped for non-locals). All scoring (`+20` profile, `+10` unique question, `+50` unique correct quiz) is **deduplicated server-side** so duplicate points cannot be farmed.
* **Fieldwork & Jury Analytics Dashboard (`GET /api/analytics`, `GET /api/export.csv`):** Tracks unique testers, segment breakdowns (`Local` vs. `Student` vs. `Visitor`), Terziere leaderboard, live question log, and one-click CSV export for statistical and educational evaluation.

---

## Verified Historical & Cultural Scope

All content is validated by our Humanities and Linguistics team using official materials from the **Associazione Corsa alla Spada e Palio** and **Comune di Camerino**:
* **Primary Sources:** *Libro Rosso del Comune di Camerino* (1345, tributes and wax candle offerings for San Venanzio on 18 May); 1515 civic chronicle (*"fu corso ad un bello palio e vinselo un Barbaro de Visse"*); 1527 suspension during the Sack of Rome; seated bronze statue of Pope Sixtus V (1587, Piazza Cavour); October 2016 earthquake survival and 2023 return to the historic center.
* **Living Re-enactment (Founded 1982):** ~1,130 m footrace (Piazza San Venanzio → Santa Maria in Via); 30 runners across three official Terzieri—**Sossanta** (White/Red), **Muralto** (White/Light Blue), and **Di Mezzo** (Green/Black); inclusive races (*Il Palietto* for university students, *Giovani in corsa* for youth, *Palio di Santa Camilla / Staffetta Rosa* women's relay); 2026 XLV Edition results (**Mathias Zagaglia** of Di Mezzo won the 7.3 kg / 165 cm Sword forged by **Stefano Bellesi**; **Muralto** won the Palio).

---

## Project Structure

```text
greenathon26-challenge1/
├── start_demo.py          # One-command launcher & health check (Ports 7426 + 8000)
├── rag_server.py          # Zero-dependency Python Gemini RAG, Quiz Bank & Telemetry Dashboard (Port 8000)
├── quiz_bank.json         # Persistent verified + AI-generated quiz questions
├── field_telemetry.json   # Local anonymized interaction telemetry (created automatically at runtime)
├── .env.example           # Environment template (copy to .env with your GEMINI_API_KEY)
└── frontend/
    ├── serve.py           # Static server + HTTP proxy relaying /api/* to Port 8000 (Port 7426)
    ├── index.html         # Main 3D story & archive UI
    ├── css/style.css      # Styling
    ├── js/                # content.js, main.js, rag.js, world3d.js
    ├── assets/photos/     # 17 real compressed Camerino festival & archive photographs
    ├── assets/photos3d/   # 6 single-image 3D depth scenes (.sog + preview JPEGs)
    └── vendor/splat/      # Local Three.js + Spark.js Gaussian splat runtime
