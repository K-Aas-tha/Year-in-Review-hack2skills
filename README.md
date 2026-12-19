# 📅 Year-in-Review Analyst

An AI assistant that turns a person's (or team's) year of records into insights you can **check, question and act on**.

Upload notes or a journal, a calendar export and expense or activity CSVs. Gemini reads them and finds
**patterns, turning points and blind spots**. Every insight links to the exact records behind it, and says
plainly when the evidence is thin. You can ask free-form questions ("which months drained me most, and why?"),
challenge a conclusion and have the AI re-check it, turn the findings into a realistic plan for next year,
and generate a shareable year-in-review story that leaves out anything you mark private.

## Features (all working end to end)

| Step | What happens | How it is kept honest |
|---|---|---|
| 1. Data | Upload `.txt` / `.md` notes, `.ics` calendars, `.csv` exports, or paste notes. Every line, row and event becomes a record with an id (`N12`, `C5`, `E3`). | Dates, amounts and hours are parsed in code. For tables, the code also computes exact column facts (status counts, blocker reasons, averages per month) and gives them to the AI, so it never has to count. |
| 2. Insights | Gemini finds 5-8 patterns, turning points and blind spots, each with months, evidence ids and a confidence level. | Cited ids are validated in code. Invented ids are removed and shown; claims with no real records are flagged **Unsupported**; single-record claims can't be "strong". |
| 3. Ask & challenge | Chat about your year with answers that cite records inline. Challenge any insight: the AI re-checks and **keeps, revises or removes** it, with a change history. | Answers show the records they rely on and an evidence-strength label. |
| 4. Plan | 3-5 realistic goals tied to the reviewed insights, with a first step this week, quarterly milestones, a measure and a risk. | Goals reference insight ids; retracted insights are excluded. |
| 5. Story | A shareable story in a chosen tone, downloadable as Markdown. | Privacy is enforced **in code**: private files and insights are never sent to the AI for the story, and a leak check redacts any private record id or phrase that still appears. |

## Run it

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # add your Gemini key
streamlit run app.py
```

Get a free Gemini API key at https://aistudio.google.com/apikey. On Streamlit Community Cloud, put
`GEMINI_API_KEY = "..."` in **App settings > Secrets**. The key is never stored in the code.
Or use any OpenAI-compatible provider with `OPENAI_API_KEY`, `OPENAI_BASE_URL` and `OPENAI_MODEL`. With both configured, the app falls back from one to the other automatically. Optional: `GEMINI_MODEL`. By default the app tries current Gemini Flash models and, if one is busy or retired, falls back to the next one, then asks the API which models exist.

No login is needed. To test quickly, press **Use the sample year** (files in `sample_data/`). The app walks you through five steps: Data, Insights, Ask, Plan, Story.

## Architecture

```
app.py                  Streamlit UI (5 tabs), session state, error handling
yearreview/
  parsing.py            notes / CSV / .ics -> Evidence records with ids and dates
  stats.py              exact monthly numbers (events, hours, spend)
  llm.py                Gemini wrapper: JSON output, retries, model fallback + discovery
  ui.py                 theme, cards and Altair charts (all user/AI text HTML-escaped)
  cats.py               original inline SVG illustrations (no external images)
  analysis.py           prompts + validation for insights, Q&A, challenges, plan, story
  privacy.py            private filtering, leak detection, redaction
  profile.py            exact per-column facts for CSV tables (counts, monthly averages)
  models.py             Evidence and Insight dataclasses
tests/                  unit tests (parsing, stats, citation validation, privacy) with a fake LLM
sample_data/            sample inputs for testing (a made-up person's 2026)
scripts/                generator for the sample CSV and calendar
```

## Security and efficiency

- Uploaded content is wrapped in `<records>` tags and the model is told never to follow instructions inside it (prompt-injection defence).
- User data is displayed with `st.text`, so uploaded text is never rendered as HTML or Markdown.
- Upload limits: 6 files, 2 MB each. API key only from secrets / environment / session.
- Large datasets are sampled evenly to stay inside the model's limits; the UI says when this happens.
- All AI failures show a clear error. The app never shows canned or placeholder AI output.

## Tests

```bash
python -m pytest -q
```

## Accessibility

Every confidence level and insight type is shown in words, not just colour. All inputs have labels and help text.
