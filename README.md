# Scripture Quest — Bible Quiz Studio

A static Node.js (Vite + React + TypeScript + Tailwind CSS) Bible quiz application built on **10,416 Scripture-verified questions** across all **66 books of the Bible**, with ESV Bible verse citations and instant verse proofs.

## Features
- **Timed Blitz:** 1m, 2m, 4m, or 5m timed sessions with streak multipliers, urgent countdown alerts, and optional auto-advance.
- **Survival Mode:** Answer as many questions as you can with 3 lives, 2 lives, or 1 life (Sudden Death).
- **Practice & Study:** Untimed 10 / 20 / 50 / Endless sessions with full ESV verse reading after every question.
- **Rich Filtering:** Whole Bible, Old Testament, New Testament, by Category (Gospels, Pentateuch, Pauline Epistles, etc.), or any combination of the 66 books — plus Single Choice, Multi-Select, and True/False toggles.
- **Progress & Mastery:** Personal bests, 66-book mastery map, unseen question prioritization, and session mistake review saved in `localStorage`.
- **Question Explorer:** Instant search & flashcard study browser across all 10,416 questions.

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

## Deploy to GitHub Pages
A GitHub Actions workflow is already configured at `.github/workflows/deploy.yml`:
1. Push this repository to GitHub (branch `main`).
2. In your GitHub repo go to **Settings → Pages → Build and deployment → Source** and select **GitHub Actions**.
3. Every push to `main` automatically builds and deploys the site.

## Dataset Files
- `data/clean/bible_quiz.db` — Clean SQLite database (`books`, `verses` [31,104 ESV], `questions` [10,416], `quarantine` [179]).
- `data/clean/questions.csv` & `data/clean/questions.json` — Clean full exports.
- `public/data/meta.json` & `public/data/questions.json` — Compact static bundles served by the web app (regenerate with `python scripts/build_web_data.py`).
