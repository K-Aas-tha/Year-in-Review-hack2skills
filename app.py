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
from yearreview.llm import LLM, LLMError
from yearreview.models import Evidence, Insight
from yearreview.parsing import parse_files
from yearreview.privacy import find_leaks, private_evidence_ids, redact, shareable_insights
from yearreview.stats import coverage, monthly_stats

MAX_FILES = 6
MAX_FILE_BYTES = 2 * 1024 * 1024
ALLOWED_TYPES = ["txt", "md", "csv", "ics"]
SAMPLE_DIR = Path(__file__).parent / "sample_data"
KIND_LABEL = {"pattern": "Pattern", "turning_point": "Turning point", "blind_spot": "Blind spot"}
CONF_LABEL = {"strong": "Strong evidence", "moderate": "Moderate evidence", "thin": "Thin evidence"}

st.set_page_config(page_title="Year-in-Review Analyst", page_icon="📅", layout="wide")


# ---------- setup ----------
def get_api_key() -> str:
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:  # no secrets file locally
        key = ""
    return key or os.environ.get("GEMINI_API_KEY", "") or st.session_state.get("user_key", "")


def get_llm() -> LLM | None:
    key = get_api_key()
    if not key:
        return None
    model = os.environ.get("GEMINI_MODEL") or None
    try:
        model = model or st.secrets.get("GEMINI_MODEL", None)
    except Exception:
        pass
    return LLM(api_key=key, model=model)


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
    with st.spinner(label):
        try:
            return fn(llm, *args, **kwargs)
        except LLMError as exc:
            st.error(f"The AI step failed: {exc}")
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
                st.markdown(f"**{e.id}** · {e.date or 'undated'} · `{e.source}`")
                st.text(e.text)  # st.text: shows user data literally, no markdown/HTML rendering


# ---------- sidebar ----------
init_state()
with st.sidebar:
    st.header("Year-in-Review Analyst")
    st.caption("Your year, read by AI, every claim backed by your own records.")
    if get_api_key():
        st.success("AI connected (Gemini)")
    else:
        st.warning("No API key configured.")
        st.text_input("Gemini API key (kept only in this session)", type="password", key="user_key",
                      help="Free key: aistudio.google.com/apikey")
    st.divider()
    cov = coverage(st.session_state.evidence)
    st.metric("Records loaded", cov["total"])
    st.caption(f"Notes: {cov['notes']} · CSV rows: {cov['csv']} · Calendar events: {cov['calendar']} · Dated: {cov['dated']}")
    st.divider()
    st.caption("Privacy: files you mark private never go into the shareable story. Your API key is never stored in code.")

st.title("📅 Year-in-Review Analyst")
st.write("Turn a year of notes, calendar exports and spending or activity CSVs into insights you can check, question and act on.")

tab_data, tab_insights, tab_ask, tab_plan, tab_story = st.tabs(
    ["1. Your data", "2. Insights", "3. Ask & challenge", "4. Next year's plan", "5. Shareable story"])

# ---------- 1. data ----------
with tab_data:
    st.subheader("Add your year")
    st.write("Upload notes or journals (.txt, .md), calendar exports (.ics) and expense or activity exports (.csv).")
    uploads = st.file_uploader("Files", type=ALLOWED_TYPES, accept_multiple_files=True,
                               help=f"Up to {MAX_FILES} files, 2 MB each.")
    pasted = st.text_area("Or paste notes here (one entry per line, dates help)", height=120,
                          placeholder="2026-03-14 Worked till midnight again for the launch...")
    c1, c2 = st.columns(2)
    load_clicked = c1.button("Load my data", type="primary", width="stretch")
    sample_clicked = c2.button("Try with sample data", width="stretch",
                               help="Loads the sample journal, expenses CSV and calendar in sample_data/.")

    if load_clicked or sample_clicked:
        files: list[tuple[str, str]] = []
        errors: list[str] = []
        if sample_clicked:
            for p in sorted(SAMPLE_DIR.iterdir()):
                if p.suffix.lstrip(".") in ALLOWED_TYPES:
                    files.append((p.name, p.read_text(encoding="utf-8")))
        else:
            for f in (uploads or [])[:MAX_FILES]:
                if f.size > MAX_FILE_BYTES:
                    errors.append(f"{f.name} is over 2 MB and was skipped.")
                    continue
                try:
                    files.append((f.name, f.getvalue().decode("utf-8", errors="replace")))
                except Exception:
                    errors.append(f"Could not read {f.name}.")
            if uploads and len(uploads) > MAX_FILES:
                errors.append(f"Only the first {MAX_FILES} files were used.")
            if pasted.strip():
                files.append(("pasted-notes.txt", pasted))
        for e in errors:
            st.warning(e)
        evidence = parse_files(files)
        if not evidence:
            st.error("No usable records were found. Add a file or paste some notes.")
        else:
            st.session_state.evidence = evidence
            st.session_state.sources = [name for name, _ in files]
            st.session_state.private_sources = set()
            reset_results()
            st.success(f"Loaded {len(evidence)} records from {len(files)} source(s). Open the Insights tab.")

    if st.session_state.evidence:
        stats = monthly_stats(st.session_state.evidence)
        if stats:
            st.subheader("Your year at a glance (computed exactly from your files)")
            df = pd.DataFrame(stats).T
            df.index.name = "month"
            m1, m2, m3 = st.columns(3)
            busiest = df["events"].idxmax() if df["events"].sum() else None
            heavy = df["event_hours"].idxmax() if df["event_hours"].sum() else None
            spend = df["amount_total"].idxmax() if df["amount_total"].sum() else None
            m1.metric("Most events", busiest or "n/a", f"{df['events'].max():g} events" if busiest else None)
            m2.metric("Most hours booked", heavy or "n/a", f"{df['event_hours'].max():g} h" if heavy else None)
            m3.metric("Highest CSV total", spend or "n/a", f"{df['amount_total'].max():,.0f}" if spend else None)
            chart_cols = [c for c in ["notes", "events", "event_hours"] if df[c].sum()]
            if chart_cols:
                st.bar_chart(df[chart_cols])
            if df["amount_total"].sum():
                st.caption("Total amount per month from your CSV")
                st.line_chart(df[["amount_total"]])
        with st.expander("See all parsed records"):
            st.dataframe(pd.DataFrame([{"id": e.id, "date": e.date, "source": e.source, "text": e.text}
                                       for e in st.session_state.evidence]),
                         width="stretch", hide_index=True)

# ---------- 2. insights ----------
with tab_insights:
    st.subheader("Patterns, turning points and blind spots")
    if not st.session_state.evidence:
        st.info("Load your data in tab 1 first.")
    else:
        focus = st.text_input("Anything you want the analysis to focus on? (optional)",
                              placeholder="e.g. my energy, money, work-life balance")
        if st.button("Analyse my year", type="primary"):
            stats = monthly_stats(st.session_state.evidence)
            result = run_ai("Reading your year... 👀", analysis.analyze, st.session_state.evidence, stats, focus)
            if result:
                summary, insights, sent = result
                st.session_state.summary, st.session_state.insights, st.session_state.sent = summary, insights, sent
                st.session_state.plan = st.session_state.story = None
        if st.session_state.summary:
            st.markdown(f"**Overview.** {st.session_state.summary}")
            total = len(st.session_state.evidence)
            if st.session_state.sent < total:
                st.caption(f"Your data was large, so an even sample of {st.session_state.sent} of {total} records was analysed.")
        for ins in st.session_state.insights:
            if ins.retracted:
                continue
            with st.container(border=True):
                st.markdown(f"**{ins.id} · {ins.title}**")
                st.caption(f"{KIND_LABEL.get(ins.kind, ins.kind)} · {CONF_LABEL.get(ins.confidence, ins.confidence)}"
                           + (f" · {', '.join(ins.months)}" if ins.months else ""))
                st.write(ins.detail)
                if ins.unsupported:
                    st.warning("Unsupported: the AI could not point to any of your records for this. Treat it with caution.")
                elif ins.confidence == "thin":
                    st.info(f"Thin evidence. {ins.confidence_reason}")
                elif ins.confidence_reason:
                    st.caption(f"Why this confidence: {ins.confidence_reason}")
                if ins.dropped_ids:
                    st.caption(f"Removed citations that don't exist in your data: {', '.join(ins.dropped_ids)}")
                show_evidence(ins.evidence_ids, ins.id)
                ins.private = st.checkbox("Private (keep out of the shareable story)", value=ins.private,
                                          key=f"priv_{ins.id}")
                if ins.history:
                    with st.expander("Change history"):
                        for h in ins.history:
                            st.text(h)

# ---------- 3. ask & challenge ----------
with tab_ask:
    st.subheader("Ask about your year")
    if not st.session_state.evidence:
        st.info("Load your data in tab 1 first.")
    else:
        st.caption("Try: \"Which months drained me most, and why?\" or \"What did I spend more on after June?\"")
        for msg in st.session_state.chat:
            with st.chat_message(msg["role"]):
                if msg["role"] == "assistant":
                    st.markdown(msg["content"])
                else:
                    st.text(msg["content"])
                if msg.get("evidence_ids"):
                    st.caption(f"Evidence: {CONF_LABEL.get(msg.get('strength'), '')}")
                    show_evidence(msg["evidence_ids"], f"chat{id(msg)}")
        with st.form("ask_form", clear_on_submit=True):
            question = st.text_input("Your question", max_chars=500)
            asked = st.form_submit_button("Ask", type="primary")
        if asked and question.strip():
            stats = monthly_stats(st.session_state.evidence)
            reply = run_ai("Checking your records...", analysis.ask, question.strip(), st.session_state.evidence,
                           stats, st.session_state.insights, st.session_state.chat)
            if reply:
                st.session_state.chat.append({"role": "user", "content": question.strip()})
                st.session_state.chat.append({"role": "assistant", "content": reply["answer"],
                                              "evidence_ids": reply["evidence_ids"],
                                              "strength": reply["evidence_strength"]})
                st.rerun()

        st.divider()
        st.subheader("Challenge or reshape a conclusion")
        active = [i for i in st.session_state.insights if not i.retracted]
        if not active:
            st.info("Run the analysis in tab 2 to get insights you can challenge.")
        else:
            choice = st.selectbox("Insight", active, format_func=lambda i: f"{i.id} · {i.title}")
            objection = st.text_area("What's wrong with it, or what's missing?", max_chars=1000,
                                     placeholder="e.g. March wasn't draining, I was busy but happy. The late nights were my choice.")
            if st.button("Challenge this insight") and objection.strip():
                result = run_ai("Re-checking the records...", analysis.challenge, choice, objection.strip(),
                                st.session_state.evidence)
                if result:
                    updated, verdict, explanation = result
                    st.session_state.insights = [updated if i.id == updated.id else i for i in st.session_state.insights]
                    st.session_state.plan = st.session_state.story = None
                    show = {"keep": st.info, "revise": st.success, "retract": st.warning}[verdict]
                    word = {"keep": "Kept", "revise": "Revised", "retract": "Removed"}[verdict]
                    show(f"{word}: {explanation}")

# ---------- 4. plan ----------
with tab_plan:
    st.subheader("A realistic plan for next year")
    if not st.session_state.insights:
        st.info("Run the analysis in tab 2 first. Challenge anything that's wrong, then come back.")
    else:
        hopes = st.text_input("What do you want from next year? (optional)")
        limits = st.text_input("Any limits? Time, money, health... (optional)")
        if st.button("Build my plan", type="primary"):
            st.session_state.plan = run_ai("Planning...", analysis.plan, st.session_state.insights, hopes, limits)
        p = st.session_state.plan
        if p:
            st.markdown(f"### {p.get('theme', 'Next year')}")
            for n, g in enumerate(p.get("goals", []), start=1):
                with st.container(border=True):
                    st.markdown(f"**Goal {n}: {g.get('goal', '')}**")
                    if g.get("based_on"):
                        st.caption(f"Based on: {', '.join(g['based_on'])}")
                    st.write(g.get("why", ""))
                    st.markdown(f"**This week:** {g.get('first_step', '')}")
                    ms = g.get("milestones", {}) or {}
                    if ms:
                        st.table(pd.DataFrame({"Quarter": list(ms.keys()), "Milestone": list(ms.values())}))
                    st.caption(f"Measure: {g.get('measure', '')} · Risk: {g.get('risk', '')}")
            c1, c2 = st.columns(2)
            if p.get("keep_doing"):
                c1.markdown("**Keep doing**\n" + "\n".join(f"- {x}" for x in p["keep_doing"]))
            if p.get("stop_doing"):
                c2.markdown("**Stop doing**\n" + "\n".join(f"- {x}" for x in p["stop_doing"]))

# ---------- 5. story ----------
with tab_story:
    st.subheader("Your shareable year-in-review")
    if not st.session_state.insights:
        st.info("Run the analysis in tab 2 first.")
    else:
        st.write("Mark whole files private here. Single insights can be marked private in tab 2.")
        private_sources = set()
        for src in st.session_state.sources:
            if st.checkbox(f"Keep `{src}` private", value=src in st.session_state.private_sources, key=f"ps_{src}"):
                private_sources.add(src)
        st.session_state.private_sources = private_sources
        tone = st.radio("Tone", ["warm", "funny", "reflective", "professional"], horizontal=True)
        evidence = st.session_state.evidence
        priv_ids = private_evidence_ids(evidence, private_sources)
        sharable = shareable_insights(st.session_state.insights, priv_ids)
        hidden = len([i for i in st.session_state.insights if not i.retracted]) - len(sharable)
        st.caption(f"{len(sharable)} insight(s) will be used, {hidden} kept private.")
        if st.button("Write my story", type="primary", disabled=not sharable):
            public_evidence = [e for e in evidence if e.id not in priv_ids]
            result = run_ai("Writing your story...", analysis.story, sharable, public_evidence, tone)
            if result:
                text = str(result.get("story_markdown", ""))
                private_texts = [e.text for e in evidence if e.id in priv_ids]
                private_texts += [i.detail for i in st.session_state.insights if i.private]
                leaks = find_leaks(text, private_texts, priv_ids)
                st.session_state.story = {"title": result.get("title", "My year"),
                                          "text": redact(text, leaks), "leaks": len(leaks)}
        s = st.session_state.story
        if s:
            if s["leaks"]:
                st.warning(f"Privacy check removed {s['leaks']} private detail(s) from the story.")
            else:
                st.success("Privacy check passed: nothing private found in the story.")
            st.markdown(f"## {s['title']}")
            st.markdown(s["text"])
            st.download_button("Download story (.md)", f"# {s['title']}\n\n{s['text']}",
                               file_name="my-year-in-review.md", mime="text/markdown")
