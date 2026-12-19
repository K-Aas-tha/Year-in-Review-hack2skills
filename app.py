"""Year-in-Review Analyst - Streamlit app.

Upload a year of notes, calendar exports and CSVs. Gemini finds patterns, turning points and
blind spots, each linked to the exact records behind it. Ask questions, challenge conclusions,
get a realistic plan for next year and a shareable story that leaves out what you mark private.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from yearreview import analysis
from yearreview.llm import LLM, FallbackLLM, LLMError, openai_compatible_generate
from yearreview.models import Evidence
from yearreview.parsing import parse_files
from yearreview.privacy import find_leaks, private_evidence_ids, redact, shareable_insights
from yearreview.stats import monthly_stats
from yearreview.profile import csv_profile
from yearreview import ui

MAX_FILES = 6
MAX_FILE_BYTES = 2 * 1024 * 1024
ALLOWED_TYPES = ["txt", "md", "csv", "ics"]
SAMPLE_DIR = Path(__file__).parent / "sample_data"
CONF_LABEL = {"strong": "Strong evidence", "moderate": "Moderate evidence", "thin": "Thin evidence"}

st.set_page_config(page_title="Year-in-Review Analyst", page_icon="📅", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)  # static CSS only, no user data


# ---------- setup ----------
def get_gemini_key() -> str:
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""
    return key or os.environ.get("GEMINI_API_KEY", "") or st.session_state.get("user_key", "")


def get_api_key() -> str:
    """Any configured AI key (Gemini or OpenAI-compatible)."""
    try:
        if st.secrets.get("OPENAI_API_KEY", ""):
            return st.secrets["OPENAI_API_KEY"]
    except Exception:
        pass
    return os.environ.get("OPENAI_API_KEY", "") or get_gemini_key()


def setting(name: str) -> str:
    """Read a setting from Streamlit secrets or the environment."""
    try:
        value = st.secrets.get(name, "")
    except Exception:  # no secrets file locally
        value = ""
    return str(value or os.environ.get(name, "")).strip()


@st.cache_resource(show_spinner=False)
def _cached_llm(gemini_key: str, gemini_model: str, oa_key: str, oa_url: str, oa_model: str) -> FallbackLLM:
    """Build the provider chain once, so the working model found on the first call is reused.
    If an OpenAI-compatible key is set it goes first (faster), Gemini is the backup, or the reverse
    when AI_PROVIDER=gemini."""
    providers = []
    if gemini_key:
        providers.append(LLM(api_key=gemini_key, model=gemini_model or None))
    if oa_key and oa_url and oa_model:
        backup = LLM(generate=openai_compatible_generate(oa_key, oa_url, oa_model))
        backup.model = oa_model
        if setting("AI_PROVIDER").lower() == "gemini":
            providers.append(backup)
        else:
            providers.insert(0, backup)
    return FallbackLLM(providers)


def get_llm() -> FallbackLLM | None:
    if not get_api_key():
        return None
    return _cached_llm(get_gemini_key(), setting("GEMINI_MODEL"), setting("OPENAI_API_KEY"),
                       setting("OPENAI_BASE_URL"), setting("OPENAI_MODEL"))


def init_state() -> None:
    defaults = {"evidence": [], "sources": [], "summary": "", "insights": [], "sent": 0,
                "chat": [], "plan": None, "story": None, "private_sources": set()}
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def reset_results() -> None:
    for k in ("summary", "insights", "chat", "plan", "story"):
        st.session_state[k] = [] if k in ("insights", "chat") else (None if k in ("plan", "story") else "")


def run_ai(label: str, fn, *args, **kwargs):
    """Run an AI step with a spinner; show a clear error instead of fake output."""
    llm = get_llm()
    if llm is None:
        st.error("No Gemini API key is set. Add GEMINI_API_KEY in the app's secrets, or paste a key in the sidebar.")
        return None
    with st.spinner(f"{label}  (usually 20 to 40 seconds)"):
        try:
            return fn(llm, *args, **kwargs)
        except LLMError as exc:
            msg = str(exc)
            if any(c in msg for c in ("503", "504", "429", "DEADLINE", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "timed out")):
                st.error("The AI service is very busy right now and didn't answer in time. Please press the button again.")
                with st.expander("Technical details"):
                    st.text(msg[:600])
            else:
                st.error(f"The AI step failed: {msg[:400]}")
        except Exception as exc:  # unexpected SDK/network error
            st.error(f"Something went wrong talking to the AI: {str(exc)[:300]}")
    return None


def evidence_map() -> dict[str, Evidence]:
    return {e.id: e for e in st.session_state.evidence}


def show_evidence(ids: list[str], key: str) -> None:
    emap = evidence_map()
    with st.expander(f"Show the {len(ids)} record(s) behind this", expanded=False):
        if not ids:
            st.write("No records support this.")
        for i in ids:
            e = emap.get(i)
            if e:
                st.markdown(f"**{e.id}** | {e.date or 'undated'} | `{e.source}`")
                st.text(e.text)  # st.text: shows user data literally, no markdown/HTML rendering



STEPS = ["1  Data", "2  Insights", "3  Ask", "4  Plan", "5  Story"]


def go(step: int) -> None:
    st.session_state.step = STEPS[step]


NEXT_TEXT = {
    1: ("Next: find the patterns", "Your data is in. Let the AI read your year."),
    2: ("Next: ask and push back", "Ask anything about your year, or challenge an insight that feels wrong."),
    3: ("Next: plan the year ahead", "Turn what you kept into a realistic plan."),
    4: ("Last step: your shareable story", "Choose what stays private and get a story you can post."),
}


def next_button(step: int, label: str, disabled: bool = False) -> None:
    title, text = NEXT_TEXT[step]
    c1, c2 = st.columns([3, 1], vertical_alignment="center")
    c1.markdown(ui.next_card(title, text), unsafe_allow_html=True)
    c2.button(label, type="primary", on_click=go, args=(step,), disabled=disabled, key=f"next_{step}",
              width="stretch")


def heading(eyebrow: str, title: str, sub: str = "") -> None:
    st.markdown(ui.section(eyebrow, title, sub), unsafe_allow_html=True)


def empty(icon: str, text: str, back_to: int | None = None) -> None:
    st.markdown(ui.empty(icon, text), unsafe_allow_html=True)
    if back_to is not None:
        st.button(f"Go to {STEPS[back_to][3:]}", on_click=go, args=(back_to,), key=f"back_{icon}")


def load_files(files: list[tuple[str, str]], errors: list[str]) -> None:
    for e in errors:
        st.warning(e)
    evidence = parse_files(files)
    if not evidence:
        st.error("No usable records were found. Add a file or paste a few dated notes.")
        return
    st.session_state.evidence = evidence
    st.session_state.sources = [name for name, _ in files]
    st.session_state.private_sources = set()
    reset_results()
    st.session_state.goto = 1  # jump to insights on the next run
    st.rerun()


def year_in_numbers() -> None:
    stats = monthly_stats(st.session_state.evidence)
    if not stats:
        return
    df = pd.DataFrame(stats).T

    def top(col):
        return ui.month_label(df[col].idxmax()), df[col].max()
    tiles = [("Records", str(len(st.session_state.evidence)), f"across {len(stats)} months")]
    m, v = top("records")
    tiles.append(("Most active month", m, f"{v:g} records"))
    if df["event_hours"].sum():
        m, v = top("event_hours")
        tiles.append(("Most hours", m, f"{v:,.1f} hours"))
    if df["amount_total"].sum():
        m, v = top("amount_total")
        tiles.append(("Biggest spend", m, f"{v:,.0f} spent"))
    if df["notes"].sum() and len(tiles) < 4:
        m, v = top("notes")
        tiles.append(("Most written", m, f"{v:g} journal entries"))
    if len(tiles) < 4:
        quiet = df["records"].idxmin()
        tiles.append(("Quietest month", ui.month_label(quiet), f"{df['records'].min():g} records"))
    st.markdown(ui.stat_cards(tiles[:4]), unsafe_allow_html=True)
    with st.expander("Charts, exact facts and raw records (computed from your files, no AI)"):
        st.markdown("**How intense each month was** (brighter = more)")
        st.altair_chart(ui.intensity_heatmap(stats), width="stretch")
        if df["amount_total"].sum():
            st.markdown("**Spending through the year**")
            st.altair_chart(ui.spend_chart(stats), width="stretch")
        for source, prof in csv_profile(st.session_state.evidence).items():
            if not (prof["categorical"] or prof["numeric"]):
                continue
            st.markdown(f"**Exact facts from `{source}`**")
            p1, p2 = st.columns(2, gap="medium")
            with p1:
                if prof["categorical"]:
                    col = st.selectbox("Count by", list(prof["categorical"]), key=f"cat_{source}")
                    st.altair_chart(ui.category_bars(dict(prof["categorical"][col]), col), width="stretch")
            with p2:
                if prof["numeric"]:
                    col = st.selectbox("Average per month", list(prof["numeric"]), key=f"num_{source}")
                    st.altair_chart(ui.numeric_line(prof["numeric"][col], col), width="stretch")
        st.dataframe(pd.DataFrame([{"id": e.id, "date": e.date, "source": e.source, "text": e.text}
                                   for e in st.session_state.evidence]), width="stretch", hide_index=True)


# ---------- page ----------
init_state()
st.session_state.setdefault("step", STEPS[0])
if "goto" in st.session_state:  # set before the step widget is drawn
    st.session_state.step = STEPS[st.session_state.pop("goto")]
    st.toast("Your year is loaded. Next: find the patterns 🐾")
ai_on = bool(get_api_key())
st.markdown(ui.topbar(ai_on), unsafe_allow_html=True)
if st.session_state.step == STEPS[0] and not st.session_state.evidence:
    st.markdown(ui.hero(), unsafe_allow_html=True)
with st.container(key="stepper"):
    st.segmented_control("Steps", STEPS, key="step", label_visibility="collapsed", width="stretch", required=True)
step = st.session_state.step or STEPS[0]

# ---------- 1. data ----------
if step == STEPS[0]:
    heading("Step 1", "Bring in your year", "Notes or a journal, a calendar export, a spending or activity CSV. Mix and match.")
    if not ai_on:
        st.warning("No Gemini API key is set for this app yet. Paste one below to try it (kept only in this browser tab).")
        st.text_input("Gemini API key", type="password", key="user_key", help="Free key: aistudio.google.com/apikey")
    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.container(key="panel_upload"):
            st.markdown("**Your own files**")
            uploads = st.file_uploader("Upload files", type=ALLOWED_TYPES, accept_multiple_files=True,
                                       label_visibility="collapsed",
                                       help=f"Up to {MAX_FILES} files, 2 MB each: .txt .md .csv .ics")
            pasted = st.text_area("Or paste notes, one entry per line", height=110,
                                  placeholder="2026-03-14  Worked till midnight again for the launch")
            if st.button("Analyse these files", type="primary", width="stretch"):
                files, errors = [], []
                for f in (uploads or [])[:MAX_FILES]:
                    if f.size > MAX_FILE_BYTES:
                        errors.append(f"{f.name} is over 2 MB and was skipped.")
                        continue
                    files.append((f.name, f.getvalue().decode("utf-8", errors="replace")))
                if uploads and len(uploads) > MAX_FILES:
                    errors.append(f"Only the first {MAX_FILES} files were used.")
                if pasted.strip():
                    files.append(("pasted-notes.txt", pasted))
                load_files(files, errors)
    with right:
        with st.container(key="panel_sample"):
            st.markdown(ui.sample_card(), unsafe_allow_html=True)
            if st.button("Use the sample year", width="stretch"):
                load_files([(p.name, p.read_text(encoding="utf-8")) for p in sorted(SAMPLE_DIR.iterdir())
                            if p.suffix.lstrip(".") in ALLOWED_TYPES], [])

    if st.session_state.evidence:
        st.success(f"Loaded {len(st.session_state.evidence)} records from: {', '.join(st.session_state.sources)}")
        next_button(1, "Continue  →")

# ---------- 2. insights ----------
elif step == STEPS[1]:
    heading("Step 2", "What your year was really about", "Patterns, turning points and blind spots, each backed by your own records.")
    if not st.session_state.evidence:
        empty("🗂️", "Add your data first, or use the sample year.", 0)
    else:
        year_in_numbers()
        c1, c2 = st.columns([4, 1], gap="small", vertical_alignment="bottom")
        focus = c1.text_input("Focus (optional)", placeholder="e.g. my energy, money, work-life balance")
        label = "Analyse again" if st.session_state.insights else "Analyse my year"
        if c2.button(label, type="primary", width="stretch"):
            result = run_ai(ui.loading_line(), analysis.analyze, st.session_state.evidence,
                            monthly_stats(st.session_state.evidence), focus)
            if result:
                st.balloons()
                st.session_state.summary, st.session_state.insights, st.session_state.sent = result
                st.session_state.plan = st.session_state.story = None
        if st.session_state.summary:
            st.markdown(ui.overview(st.session_state.summary), unsafe_allow_html=True)
            total = len(st.session_state.evidence)
            if st.session_state.sent < total:
                st.caption(f"Your data was large, so an even sample of {st.session_state.sent} of {total} records was read.")
            timeline = ui.insight_timeline(st.session_state.insights)
            if timeline is not None:
                with st.expander("When each insight happened", expanded=True):
                    st.altair_chart(timeline, width="stretch")
        active = [i for i in st.session_state.insights if not i.retracted]
        if active:
            kinds = {"All": None, "Patterns": "pattern", "Turning points": "turning_point", "Blind spots": "blind_spot"}
            pick = st.segmented_control("Show", list(kinds), default="All", key="kind_filter")
            for ins in active:
                if kinds.get(pick or "All") not in (None, ins.kind):
                    continue
                with st.container(key=f"ins_{ins.id}"):
                    st.markdown(ui.insight_card(ins), unsafe_allow_html=True)  # all text escaped in ui.py
                    if ins.confidence_reason and not ins.unsupported and ins.confidence != "thin":
                        st.caption(f"Why this confidence: {ins.confidence_reason}")
                    if ins.dropped_ids:
                        st.caption(f"Removed citations that don't exist in your data: {', '.join(ins.dropped_ids)}")
                    show_evidence(ins.evidence_ids, ins.id)
                    ins.private = st.toggle("Keep private (leave out of the shareable story)", value=ins.private,
                                            key=f"priv_{ins.id}")
                    if ins.history:
                        with st.expander("What changed"):
                            for h in ins.history:
                                st.text(h)
            next_button(2, "Continue  →")

# ---------- 3. ask & challenge ----------
elif step == STEPS[2]:
    heading("Step 3", "Ask your year anything", "Every answer points to the records it used. Disagree with something? Challenge it.")
    if not st.session_state.evidence:
        empty("💬", "Add your data first.", 0)
    else:
        chat_col, side_col = st.columns([3, 2], gap="large")
        with chat_col:
            with st.container(key="panel_chat"):
                if not st.session_state.chat:
                    st.markdown(ui.suggestions(), unsafe_allow_html=True)
                for n, msg in enumerate(st.session_state.chat):
                    with st.chat_message(msg["role"]):
                        if msg["role"] == "assistant":
                            st.markdown(msg["content"])
                            if msg.get("evidence_ids"):
                                st.caption(CONF_LABEL.get(msg.get("strength"), ""))
                                show_evidence(msg["evidence_ids"], f"chat{n}")
                        else:
                            st.text(msg["content"])
                with st.form("ask_form", clear_on_submit=True, border=False):
                    q1, q2 = st.columns([5, 1], vertical_alignment="bottom")
                    question = q1.text_input("Your question", max_chars=500,
                                             placeholder="Which months drained me most, and why?")
                    asked = q2.form_submit_button("Ask", type="primary", width="stretch")
                if asked and question.strip():
                    if any(w in question.lower() for w in ("kitty", "meow", "who is the best", "who's the best")):
                        st.toast("🐱 meow. Yours will be THE BEST 👀")
                    reply = run_ai(ui.loading_line(), analysis.ask, question.strip(), st.session_state.evidence,
                                   monthly_stats(st.session_state.evidence), st.session_state.insights,
                                   st.session_state.chat)
                    if reply:
                        st.session_state.chat += [
                            {"role": "user", "content": question.strip()},
                            {"role": "assistant", "content": reply["answer"], "evidence_ids": reply["evidence_ids"],
                             "strength": reply["evidence_strength"]}]
                        st.rerun()
        with side_col:
            with st.container(key="panel_challenge"):
                st.markdown("**Disagree with an insight?**")
                st.caption("The AI re-reads your records, then keeps it, rewrites it or drops it.")
                active = [i for i in st.session_state.insights if not i.retracted]
                if not active:
                    st.caption("Run the analysis in step 2 first.")
                else:
                    choice = st.selectbox("Insight", active, format_func=lambda i: f"{i.id}: {i.title}")
                    objection = st.text_area("What's wrong or missing?", max_chars=1000, height=110,
                                             placeholder="March wasn't draining. I was busy, but happy.")
                    if st.button("Challenge it", width="stretch") and objection.strip():
                        result = run_ai(ui.loading_line(), analysis.challenge, choice, objection.strip(),
                                        st.session_state.evidence)
                        if result:
                            updated, verdict, explanation = result
                            st.session_state.insights = [updated if i.id == updated.id else i
                                                         for i in st.session_state.insights]
                            st.session_state.plan = st.session_state.story = None
                            show = {"keep": st.info, "revise": st.success, "retract": st.warning}[verdict]
                            word = {"keep": "Kept", "revise": "Rewritten", "retract": "Dropped"}[verdict]
                            show(f"{word}: {explanation}")
        next_button(3, "Continue  →", disabled=not st.session_state.insights)

# ---------- 4. plan ----------
elif step == STEPS[3]:
    heading("Step 4", "A realistic plan for next year", "Built only from the insights you kept, with a first step for this week.")
    if not st.session_state.insights:
        empty("🎯", "Run the analysis in step 2 first.", 1)
    else:
        c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
        hopes = c1.text_input("What do you want from next year?", placeholder="optional")
        limits = c2.text_input("Any limits?", placeholder="time, money, health... (optional)")
        if c3.button("Build my plan", type="primary", width="stretch"):
            st.session_state.plan = run_ai(ui.loading_line(), analysis.plan, st.session_state.insights, hopes, limits)
        p = st.session_state.plan
        if p:
            st.markdown(ui.theme_line(p.get("theme", "Next year")), unsafe_allow_html=True)
            for n, g in enumerate(p.get("goals", []), start=1):
                st.markdown(ui.goal_card(n, g), unsafe_allow_html=True)
            st.markdown(ui.keep_stop(p.get("keep_doing", []), p.get("stop_doing", [])), unsafe_allow_html=True)
            next_button(4, "Continue  →")

# ---------- 5. story ----------
elif step == STEPS[4]:
    heading("Step 5", "Your year, ready to share", "Anything you mark private never reaches the story. We check the result too.")
    if not st.session_state.insights:
        empty("📖", "Run the analysis in step 2 first.", 1)
    else:
        evidence = st.session_state.evidence
        settings, preview = st.columns([1, 2], gap="large")
        with settings:
            with st.container(key="panel_story"):
                st.markdown("**Keep these files private**")
                private_sources = set()
                for src in st.session_state.sources:
                    if st.toggle(src, value=src in st.session_state.private_sources, key=f"ps_{src}"):
                        private_sources.add(src)
                st.session_state.private_sources = private_sources
                tone = st.selectbox("Tone", ["warm", "funny", "reflective", "professional"])
                priv_ids = private_evidence_ids(evidence, private_sources)
                sharable = shareable_insights(st.session_state.insights, priv_ids)
                hidden = len([i for i in st.session_state.insights if not i.retracted]) - len(sharable)
                st.caption(f"Using {len(sharable)} insight(s). {hidden} kept private.")
                if st.button("Write my story", type="primary", width="stretch", disabled=not sharable):
                    public_evidence = [e for e in evidence if e.id not in priv_ids]
                    result = run_ai(ui.loading_line(), analysis.story, sharable, public_evidence, tone)
                    if result:
                        text = str(result.get("story_markdown", ""))
                        private_texts = [e.text for e in evidence if e.id in priv_ids]
                        private_texts += [i.detail for i in st.session_state.insights if i.private]
                        leaks = find_leaks(text, private_texts, priv_ids)
                        st.session_state.story = {"title": result.get("title", "My year"),
                                                  "text": redact(text, leaks), "leaks": len(leaks)}
        with preview:
            s = st.session_state.story
            if not s:
                st.markdown(ui.empty("📖", "Pick what stays private, choose a tone, and write your story."),
                            unsafe_allow_html=True)
            else:
                if s["leaks"]:
                    st.warning(f"Privacy check removed {s['leaks']} private detail(s) from the story.")
                else:
                    st.success("Privacy check passed. Nothing private made it into the story.")
                stats = monthly_stats([e for e in evidence if e.id not in priv_ids])
                if stats:
                    df = pd.DataFrame(stats).T
                    cards = [("Insights shared", str(len(sharable)), "each checked against my records")]
                    if df["event_hours"].sum():
                        cards.append(("Busiest month", ui.month_label(df["event_hours"].idxmax()),
                                      f"{df['event_hours'].max():g} hours booked"))
                    if df["events"].sum():
                        cards.append(("On my calendar", f"{df['events'].sum():g}", "events this year"))
                    st.markdown(ui.wrapped_cards(cards[:3]), unsafe_allow_html=True)
                with st.container(key="storybox"):
                    st.markdown('<div class="kicker">A year in review</div>', unsafe_allow_html=True)
                    st.markdown(f"# {s['title']}")
                    st.markdown(s["text"])
                st.download_button("Download story (.md)", f"# {s['title']}\n\n{s['text']}",
                                   file_name="my-year-in-review.md", mime="text/markdown")

st.markdown(ui.footer(), unsafe_allow_html=True)
