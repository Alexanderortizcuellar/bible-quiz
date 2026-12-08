# Scripture Quest — Bible Quiz Studio (EN / ES)

A static Node.js (Vite + React + TypeScript + Tailwind CSS) bilingual Bible quiz application built on **10,416 Scripture-verified questions** across all **66 books of the Bible** in **English (ESV)** and **Spanish (Reina-Valera 1960)**.

## Features
- **Bilingual EN / ES Toggle:** Switch seamlessly between English (ESV) and Spanish (RVR1960) — full UI, all 66 book names, all 10,416 questions & options, and authentic Bible verse proofs.
- **Timed Blitz:** 1m, 2m, 4m, or 5m timed sessions with streak multipliers, urgent countdown alerts, and optional auto-advance.
- **Survival Mode:** Answer as many questions as you can with 3 lives, 2 lives, or 1 life (Sudden Death).
- **Practice & Study:** Untimed 10 / 20 / 50 / Endless sessions with full ESV / RVR1960 verse reading after every question.
- **Rich Filtering:** Whole Bible, Old Testament, New Testament, by Category, or any combination of the 66 books — plus Single Choice, Multi-Select, and True/False toggles.
- **Progress & Mastery:** Personal bests, 66-book mastery map, unseen question prioritization, and session mistake review saved in `localStorage`.
- **Question Explorer:** Instant search & flashcard study browser across all 10,416 questions in both languages.

## Run Locally
```bash
npm install
npm run dev
```

## Build for Production
```bash
npm run build
npm run preview
```

## Clean Dataset Files (`data/`)
- `data/bible_quiz.db` — Clean SQLite database (`books`, `verses` [31,104 ESV], `verses_es` [31,104 RVR1960], `questions` [10,416 EN], `questions_es` [10,416 ES], `quarantine` [179]).
- `data/questions_en.csv` & `data/questions_en.json` — Clean English exports.
- `data/questions_es.csv` & `data/questions_es.json` — Clean Spanish (RVR1960) exports.
- `data/quarantine.csv` & `data/quality_report.json` — Audit trail and quality metrics.
- `public/data/meta.json`, `public/data/questions_en.json`, `public/data/questions_es.json` — Lazy-loaded static web bundles (~1 MB gzipped per language).
