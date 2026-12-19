"""Visual building blocks: theme CSS, badges, cards and charts.

Any text that comes from the user or the AI is passed through html.escape before it is
placed inside HTML, so uploaded content can never inject markup or scripts.
"""
from __future__ import annotations

import html
import random

import altair as alt

from . import cats
import pandas as pd

KIND_STYLE = {
    "pattern": ("Pattern", "#8b6cff", "●"),
    "turning_point": ("Turning point", "#2fd4b5", "●"),
    "blind_spot": ("Blind spot", "#ffb547", "●"),
}
CONF_STYLE = {"strong": ("Strong evidence", 3, "#2ecc71"),
              "moderate": ("Moderate evidence", 2, "#f1c40f"),
              "thin": ("Thin evidence", 1, "#ff6b6b")}

LOADING_LINES = [
    "Reading your whole year. Data dump, info dump, all of it 👀",
    "Asking the cat for a second opinion 🐱",
    "Counting your 2 a.m. Maggi breaks...",
    "Looking for the months that drained you...",
    "Checking every claim against your records. Har feature kaam karega.",
    "Connecting the dots across the months...",
]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700;9..144,900&family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --bg: #0b0b14; --panel: rgba(255,255,255,.045); --panel-2: rgba(255,255,255,.07);
  --line: rgba(255,255,255,.09); --text: #ecebf5; --muted: #9a9ab3;
  --violet: #8b6cff; --teal: #2fd4b5; --amber: #ffb547; --pink: #ff6b9a;
}
/* hide default Streamlit chrome */
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
#MainMenu, footer, .stDeployButton, [data-testid="stStatusWidget"] { display: none !important; visibility: hidden; }

html, body, .stApp, [class*="css"], .stMarkdown, p, label, input, textarea, button { font-family: 'Inter', sans-serif; }
.stApp {
  background:
    radial-gradient(900px 500px at 0% -10%, rgba(139,108,255,.22), transparent 60%),
    radial-gradient(800px 500px at 100% 0%, rgba(47,212,181,.14), transparent 60%),
    radial-gradient(700px 600px at 50% 110%, rgba(255,107,154,.10), transparent 60%),
    var(--bg);
  color: var(--text);
}
.block-container { padding-top: 2rem; padding-bottom: 4rem; max-width: 1120px; }
h1, h2, h3, .serif { font-family: 'Fraunces', serif !important; letter-spacing: -0.02em; }

/* hero */
.hero { position: relative; overflow: hidden; border-radius: 28px; padding: 44px 44px 36px; margin-bottom: 26px;
  background: linear-gradient(145deg, rgba(139,108,255,.20), rgba(17,17,32,.6) 45%, rgba(47,212,181,.12));
  border: 1px solid var(--line); box-shadow: 0 30px 80px -40px rgba(139,108,255,.6); }
.hero:after { content: ""; position: absolute; right: -80px; top: -80px; width: 320px; height: 320px; border-radius: 50%;
  background: conic-gradient(from 180deg, var(--violet), var(--teal), var(--pink), var(--violet)); filter: blur(70px); opacity: .35;
  animation: spin 18s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.hero .eyebrow { text-transform: uppercase; letter-spacing: .22em; font-size: .72rem; color: var(--teal); font-weight: 700; }
.hero h1 { font-size: 3.4rem; line-height: 1.02; font-weight: 900; margin: 10px 0 14px; color: #fff; position: relative; z-index: 1; }
.hero h1 em { font-style: italic; background: linear-gradient(90deg, var(--violet), var(--pink) 50%, var(--amber));
  -webkit-background-clip: text; background-clip: text; color: transparent; }
.hero p { color: #c9c8de; max-width: 640px; font-size: 1.05rem; line-height: 1.6; margin: 0; position: relative; z-index: 1; }
.hero .steps { margin-top: 22px; display: flex; gap: 8px; flex-wrap: wrap; position: relative; z-index: 1; }
.hero .steps span { background: rgba(255,255,255,.06); border: 1px solid var(--line); padding: 6px 14px;
  border-radius: 999px; font-size: .8rem; color: #e4e3f3; backdrop-filter: blur(6px); }
.hero .steps span b { color: var(--violet); margin-right: 4px; }

/* section headers */
.sec { margin: 8px 0 14px; }
.sec .eyebrow { text-transform: uppercase; letter-spacing: .2em; font-size: .7rem; color: var(--violet); font-weight: 700; }
.sec h2 { font-size: 1.9rem; margin: 4px 0 4px; color: #fff; font-weight: 700; }
.sec p { color: var(--muted); margin: 0; }

/* tabs as a segmented bar */
.stTabs [data-baseweb="tab-list"] { gap: 6px; background: rgba(255,255,255,.035); border: 1px solid var(--line);
  padding: 6px; border-radius: 999px; width: fit-content; max-width: 100%; overflow-x: auto; }
.stTabs [data-baseweb="tab"] { border-radius: 999px; padding: 8px 18px; height: auto; color: var(--muted); font-weight: 600; }
.stTabs [aria-selected="true"] { background: linear-gradient(135deg, var(--violet), #6a4cf0) !important; color: #fff !important;
  box-shadow: 0 6px 20px -6px rgba(139,108,255,.8); }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }
.stTabs [data-baseweb="tab-panel"] { padding-top: 22px; }

/* buttons */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  border-radius: 14px; padding: .6rem 1.2rem; font-weight: 600; border: 1px solid var(--line);
  background: var(--panel-2); color: var(--text); transition: all .18s ease; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--violet); transform: translateY(-1px); }
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
  background: linear-gradient(135deg, var(--violet), var(--pink)); border: none; color: #fff;
  box-shadow: 0 10px 30px -10px rgba(255,107,154,.7); }
.stButton > button[kind="primary"]:hover { filter: brightness(1.08); transform: translateY(-2px); }

/* inputs */
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea, [data-baseweb="select"] > div {
  background: rgba(255,255,255,.04) !important; border-radius: 14px !important; border-color: var(--line) !important; }
[data-testid="stFileUploaderDropzone"] { background: rgba(139,108,255,.06); border: 1.5px dashed rgba(139,108,255,.5);
  border-radius: 20px; padding: 26px; }
[data-testid="stFileUploaderDropzone"]:hover { background: rgba(139,108,255,.12); }

/* expanders, alerts, chat */
[data-testid="stExpander"] details { border-radius: 14px; border: 1px solid var(--line); background: rgba(255,255,255,.025); }
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stChatMessage"] { background: var(--panel); border: 1px solid var(--line); border-radius: 18px; padding: 14px 16px; }
[data-testid="stVegaLiteChart"] { background: var(--panel); border: 1px solid var(--line); border-radius: 20px; padding: 14px; }

/* sidebar */
[data-testid="stSidebar"] { background: rgba(10,10,20,.85); border-right: 1px solid var(--line); }
[data-testid="stSidebar"] h2 { font-family: 'Fraunces', serif; }

/* stat tiles */
.stat-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; margin: 6px 0 22px; }
.stat { border-radius: 20px; padding: 18px 20px; background: var(--panel); border: 1px solid var(--line);
  position: relative; overflow: hidden; }
.stat:before { content: ""; position: absolute; inset: 0 0 auto 0; height: 3px; background: var(--c, var(--violet)); }
.stat .label { color: var(--muted); font-size: .72rem; text-transform: uppercase; letter-spacing: .14em; font-weight: 600; }
.stat .value { font-family: 'Fraunces', serif; color: #fff; font-size: 2rem; font-weight: 700; margin: 6px 0 2px; }
.stat .sub { color: var(--muted); font-size: .84rem; }

/* insight cards */
.icard { border-radius: 22px; padding: 22px 24px 18px; margin: 8px 0 6px; background: var(--panel);
  border: 1px solid var(--line); position: relative; overflow: hidden; transition: transform .2s ease, border-color .2s; }
.icard:hover { transform: translateY(-2px); border-color: color-mix(in srgb, var(--accent) 60%, transparent); }
.icard:before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--accent); }
.icard .num { position: absolute; right: 20px; top: 8px; font-family: 'Fraunces', serif; font-size: 3.4rem; font-weight: 900;
  color: color-mix(in srgb, var(--accent) 22%, transparent); }
.icard h3 { margin: 12px 0 8px; font-size: 1.35rem; color: #fff; font-weight: 700; padding-right: 60px; }
.icard p { color: #d4d3e6; margin: 0; line-height: 1.65; }
.badge { display: inline-flex; align-items: center; gap: 6px; padding: 4px 11px; border-radius: 999px; font-size: .74rem;
  font-weight: 600; margin: 0 6px 4px 0; background: color-mix(in srgb, var(--c) 16%, transparent); color: var(--c);
  border: 1px solid color-mix(in srgb, var(--c) 40%, transparent); }
.meter { display: inline-flex; gap: 3px; }
.meter i { width: 12px; height: 5px; border-radius: 3px; background: rgba(255,255,255,.15); display: inline-block; }
.meter i.on { background: var(--c); }
.warn { color: #ffb4b4; font-size: .86rem; margin-top: 10px; padding: 8px 12px; border-radius: 10px; background: rgba(255,107,107,.08); }
.overview { font-family: 'Fraunces', serif; font-size: 1.35rem; line-height: 1.55; color: #f1f0fa; padding: 22px 26px;
  border-radius: 22px; background: linear-gradient(135deg, rgba(139,108,255,.14), rgba(47,212,181,.08));
  border: 1px solid var(--line); margin-bottom: 18px; }
.overview span { display: block; font-family: 'Inter', sans-serif; font-size: .7rem; letter-spacing: .2em;
  text-transform: uppercase; color: var(--teal); font-weight: 700; margin-bottom: 8px; }

/* goals */
.goal { border-radius: 22px; padding: 22px 24px; margin-bottom: 14px; background: var(--panel); border: 1px solid var(--line); }
.goal h4 { margin: 0 0 8px; color: #fff; font-family: 'Fraunces', serif; font-size: 1.3rem; }
.goal .q { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 14px; }
.goal .q div { background: rgba(139,108,255,.10); border: 1px solid rgba(139,108,255,.2); border-radius: 14px;
  padding: 10px 12px; font-size: .84rem; color: #dddcf4; }
.goal .q b { display: block; color: var(--violet); font-size: .72rem; letter-spacing: .12em; margin-bottom: 2px; }
.theme { font-family: 'Fraunces', serif; font-size: 2.2rem; font-weight: 900; line-height: 1.1; margin: 6px 0 18px;
  background: linear-gradient(90deg, #fff, #cbbcff); -webkit-background-clip: text; background-clip: text; color: transparent; }

/* wrapped + story */
.wrapped { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 20px; }
.wrapped div { border-radius: 24px; padding: 22px; color: #fff; font-weight: 600; min-height: 130px;
  animation: pop .6s ease both; box-shadow: 0 20px 40px -24px rgba(0,0,0,.8); }
.wrapped div:nth-child(2) { animation-delay: .1s; } .wrapped div:nth-child(3) { animation-delay: .2s; } .wrapped div:nth-child(4) { animation-delay: .3s; }
.wrapped b { display: block; font-family: 'Fraunces', serif; font-size: 2.2rem; font-weight: 900; margin: 6px 0; }
@keyframes pop { from { opacity: 0; transform: translateY(14px) scale(.97); } to { opacity: 1; transform: none; } }
.st-key-storybox { border-radius: 28px; padding: 34px 40px !important; background: #f6f2ea; color: #1d1b26 !important;
  box-shadow: 0 30px 80px -40px rgba(0,0,0,.9); }
.st-key-storybox * { color: #1d1b26 !important; }
.st-key-storybox h1, .st-key-storybox h2, .st-key-storybox h3 { font-family: 'Fraunces', serif !important; }
.st-key-storybox p { font-family: 'Fraunces', serif; font-size: 1.08rem; line-height: 1.75; }
.st-key-storybox .kicker { font-family: 'Inter', sans-serif; letter-spacing: .25em; font-size: .7rem; text-transform: uppercase; color: #8b6cff !important; font-weight: 700; }

/* empty state */
.empty { text-align: center; padding: 40px 20px; border-radius: 24px; border: 1px dashed var(--line); color: var(--muted); }
.empty .big { font-size: 2.6rem; }
.footer { text-align: center; color: #6c6c86; font-size: .8rem; margin-top: 60px; }

/* ---- polish pass ---- */
[class*="st-key-ins_"]{border-radius:22px;padding:6px 18px 14px!important;background:rgba(255,255,255,.035);
  border:1px solid rgba(255,255,255,.09);margin-bottom:14px;transition:border-color .2s}
[class*="st-key-ins_"]:hover{border-color:rgba(139,108,255,.45)}
[class*="st-key-ins_"] .icard{background:transparent!important;border:none!important;padding:16px 6px 4px!important;margin:0!important}
[class*="st-key-ins_"] .icard:before{display:none}
[class*="st-key-ins_"] [data-testid=stExpander] details{background:rgba(0,0,0,.18)}
.overview{font-size:1.12rem!important;line-height:1.65!important}
[data-testid=stSidebar],[data-testid=stSidebarCollapsedControl],[data-testid=stExpandSidebarButton]{display:none!important}
.block-container{max-width:1080px!important;padding-left:2rem!important;padding-right:2rem!important}
.stApp{background:radial-gradient(1000px 520px at 50% -200px,rgba(139,108,255,.28),transparent 70%),#09090f!important}
.hero{background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.015))!important;box-shadow:none!important}
.hero .status{position:absolute;right:26px;top:24px;z-index:2;font-size:.75rem;font-weight:600;padding:5px 12px;border-radius:999px;
  background:rgba(47,212,181,.12);color:#2fd4b5;border:1px solid rgba(47,212,181,.35)}
.hero .status.off{background:rgba(255,181,71,.12);color:#ffb547;border-color:rgba(255,181,71,.35)}
p,.stMarkdown p{color:#c9c8da}
.stTabs [role=tablist]{gap:4px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.09);padding:5px;border-radius:999px;width:fit-content;max-width:100%;margin-bottom:8px}
.stTabs [role=tab]{border-radius:999px;padding:9px 18px!important;color:#a7a6bd;font-weight:600;font-size:.92rem;border:none!important}
.stTabs [role=tab][aria-selected=true]{background:#fff!important;color:#0b0b14!important}
.stTabs [role=tab][aria-selected=true] *{color:#0b0b14!important}
[data-testid=stTextAreaRootElement],[data-testid=stTextInputRootElement]{background:#13131f!important;border:1px solid rgba(255,255,255,.1)!important;border-radius:14px!important}
.stTextArea textarea,.stTextInput input{background:transparent!important}
[data-testid=stBaseButton-secondary]{background:transparent!important;border:1px solid rgba(255,255,255,.18)!important;color:#ecebf5!important;border-radius:14px!important}
[data-testid=stBaseButton-secondary]:hover{border-color:#8b6cff!important;background:rgba(139,108,255,.08)!important}
[data-testid=stBaseButton-primary],[data-testid=stBaseButton-primaryFormSubmit]{background:#fff!important;color:#0b0b14!important;border:none!important;border-radius:14px!important;font-weight:700!important;box-shadow:0 8px 30px -10px rgba(139,108,255,.9)!important}
[data-testid=stBaseButton-primary] *,[data-testid=stBaseButton-primaryFormSubmit] *{color:#0b0b14!important}

/* ---- structure pass ---- */
.block-container{padding-top:1.2rem!important}
.topbar{display:flex;align-items:center;justify-content:space-between;padding:6px 2px 18px;margin-bottom:6px;
  border-bottom:1px solid rgba(255,255,255,.07)}
.topbar .brand{display:flex;align-items:center;gap:10px;font-family:'Fraunces',serif;font-weight:700;font-size:1.25rem;color:#fff}
.topbar .logo{width:30px;height:30px;border-radius:9px;background:linear-gradient(135deg,#8b6cff,#ff6b9a);
  display:grid;place-items:center;font-family:'Inter';font-size:.8rem;font-weight:800;color:#fff}
.topbar .chip{font-size:.75rem;font-weight:600;padding:5px 12px;border-radius:999px;background:rgba(47,212,181,.12);
  color:#2fd4b5;border:1px solid rgba(47,212,181,.35)}
.topbar .chip.off{background:rgba(255,181,71,.12);color:#ffb547;border-color:rgba(255,181,71,.35)}
.hero{padding:40px 40px 34px!important;margin-top:8px}
.st-key-stepper{margin:6px 0 10px}
.st-key-stepper [role=radiogroup]{width:100%;display:flex;gap:6px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);border-radius:18px;padding:6px}
.st-key-stepper [role=radio]{flex:1 1 0;justify-content:center;border-radius:13px!important;padding:10px 8px!important;border:none!important}
[data-testid=stHeaderActionElements],.stMarkdown a[href^="#"]{display:none!important}
.st-key-stepper [data-testid=stButtonGroup]{width:100%}
.st-key-stepper [data-testid=stButtonGroup] > div{width:100%;display:flex;gap:6px;flex-wrap:wrap;background:rgba(255,255,255,.035);
  border:1px solid rgba(255,255,255,.08);border-radius:18px;padding:6px}
.st-key-stepper button{flex:1 1 0;border-radius:13px!important;border:none!important;background:transparent!important;
  color:#a7a6bd!important;font-weight:600!important;padding:10px 8px!important;min-height:0!important}
.st-key-stepper button:hover{background:rgba(255,255,255,.05)!important;color:#fff!important}
.st-key-stepper button[kind*="Active"],.st-key-stepper button[aria-pressed="true"],.st-key-stepper button[aria-checked="true"]{background:#fff!important;color:#0b0b14!important}
.st-key-stepper button[kind*="Active"] *,.st-key-stepper button[aria-pressed="true"] *,.st-key-stepper button[aria-checked="true"] *{color:#0b0b14!important}
[class*="st-key-panel_"]{border-radius:22px;padding:20px 22px!important;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.09)}
.sample{border-radius:16px;padding:4px 2px 6px}
.sample .tag{display:inline-block;font-size:.7rem;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:#2fd4b5;margin-bottom:6px}
.sample h4{font-family:'Fraunces',serif;color:#fff;font-size:1.25rem;margin:0 0 8px}
.sample p{font-size:.92rem;color:#bdbccf;margin:0 0 10px;line-height:1.55}
.sample ul{margin:0;padding-left:0;list-style:none}
.sample li{font-size:.86rem;color:#d6d5e6;padding:5px 0;border-top:1px solid rgba(255,255,255,.06)}
.sample li span{color:#8b8aa3;float:right}
.sugg{display:flex;flex-wrap:wrap;gap:8px;margin:2px 0 14px}
.sugg div{font-size:.84rem;padding:8px 12px;border-radius:12px;background:rgba(139,108,255,.1);border:1px solid rgba(139,108,255,.25);color:#dcd6ff}
.sugg-title{font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;color:#8b8aa3;font-weight:700;margin-bottom:8px}
.ks{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:6px}
.ks div{border-radius:20px;padding:18px 20px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.09)}
.ks h5{margin:0 0 8px;font-size:.78rem;letter-spacing:.14em;text-transform:uppercase}
.ks li{color:#d6d5e6;font-size:.92rem;margin:4px 0}
.st-key-storybox{padding:30px 34px!important}
[data-testid=stChatMessage] h1,[data-testid=stChatMessage] h2,[data-testid=stChatMessage] h3{font-size:1.05rem!important;margin:.6rem 0 .3rem!important}
.sugg-title + .sugg div{cursor:default}
</style>
"""

CSS += f"""<style>
.stApp{{background:radial-gradient(1000px 520px at 50% -200px,rgba(139,108,255,.28),transparent 70%),
  {cats.paw_background_css()}, #09090f !important;}}
</style>"""
CSS += """<style>
.hero{padding-right:230px!important}
.hero .peek{position:absolute;right:28px;bottom:-14px;width:190px;z-index:2;animation:bob 4s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.topbar .logo{background:none!important;width:38px;height:28px;overflow:hidden}
.topbar .logo svg{width:38px;height:auto}
.empty .sleep{width:170px;margin:0 auto 6px;opacity:.95}
.empty{background:rgba(255,255,255,.02)}
.footer{position:relative;padding-top:56px;overflow:hidden}
.footer .walker{position:absolute;top:0;width:64px;animation:walk 22s linear infinite}
@keyframes walk{from{left:-70px}to{left:100%}}
.nextcard{display:flex;gap:14px;align-items:center;padding:18px 20px;border-radius:20px;margin:22px 0 10px;
  background:linear-gradient(135deg,rgba(139,108,255,.18),rgba(255,107,154,.10));border:1px solid rgba(139,108,255,.35)}
.nextcard .paw{font-size:1.6rem}
.nextcard b{display:block;color:#fff;font-size:1.02rem}
.nextcard span{color:#c9c8da;font-size:.9rem}
@media (max-width:760px){.hero{padding-right:40px!important}.hero .peek{width:120px;opacity:.5}}
</style>"""

WRAP_COLORS = ["linear-gradient(145deg,#8b6cff,#c04fd8)", "linear-gradient(145deg,#2fd4b5,#1b8f8a)",
               "linear-gradient(145deg,#ffb547,#ff6b6b)", "linear-gradient(145deg,#ff6b9a,#8b6cff)"]


def esc(text: object) -> str:
    return html.escape(str(text or ""))


def loading_line() -> str:
    return random.choice(LOADING_LINES)


def hero() -> str:
    return "".join(["""<div class="hero">""", """<div class="eyebrow">Year-in-Review Analyst</div>
<h1>Your year, <em>actually</em> understood.</h1>
<p>Drop in your notes, calendar and spending. AI finds the patterns, turning points and blind spots, and every claim
points to the exact line in your own records. Push back on anything. Then plan next year and share the story.</p>
<div class="steps"><span><b>01</b>Add your data</span><span><b>02</b>See patterns</span><span><b>03</b>Ask &amp; push back</span>
<span><b>04</b>Plan next year</span><span><b>05</b>Share your story</span></div>""",
                    f'<div class="peek">{cats.PEEK}</div></div>'])


def month_label(m: str) -> str:
    """'2026-09' -> 'Sep 2026'."""
    try:
        y, mm = m.split("-")[:2]
        return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(mm) - 1] + " " + y
    except (ValueError, IndexError):
        return m


def section(eyebrow: str, title: str, sub: str = "") -> str:
    return (f'<div class="sec"><div class="eyebrow">{esc(eyebrow)}</div><h2>{esc(title)}</h2>'
            f'{"<p>" + esc(sub) + "</p>" if sub else ""}</div>')


def empty(icon: str, text: str) -> str:
    return f'<div class="empty"><div class="sleep">{cats.SLEEP}</div><p>{esc(text)}</p></div>'


def overview(text: str) -> str:
    return f'<div class="overview"><span>Your year in one breath</span>{esc(text)}</div>'


def theme_line(text: str) -> str:
    return f'<div class="theme">{esc(text)}</div>'


STAT_COLORS = ["#8b6cff", "#2fd4b5", "#ffb547", "#ff6b9a"]


def stat_cards(items: list[tuple[str, str, str]]) -> str:
    cells = "".join(f'<div class="stat" style="--c:{STAT_COLORS[n % 4]}"><div class="label">{esc(l)}</div>'
                    f'<div class="value">{esc(v)}</div><div class="sub">{esc(s)}</div></div>'
                    for n, (l, v, s) in enumerate(items))
    return f'<div class="stat-row">{cells}</div>'


def insight_card(ins) -> str:
    label, color, icon = KIND_STYLE.get(ins.kind, KIND_STYLE["pattern"])
    clabel, level, ccolor = CONF_STYLE.get(ins.confidence, CONF_STYLE["thin"])
    meter = "".join(f'<i class="{"on" if n < level else ""}"></i>' for n in range(3))
    months = "".join(f'<span class="badge" style="--c:#8f95b2">{esc(month_label(m))}</span>' for m in ins.months[:4])
    warn = ""
    if ins.unsupported:
        warn = '<div class="warn">⚠ Unsupported: no matching records were found. Treat with caution.</div>'
    elif ins.confidence == "thin":
        warn = f'<div class="warn">Thin evidence. {esc(ins.confidence_reason)}</div>'
    return (f'<div class="icard" style="--accent:{color}">'
            f'<span class="badge" style="--c:{color}">{icon} {label}</span>'
            f'<span class="badge" style="--c:{ccolor}">{clabel}<span class="meter" style="--c:{ccolor}">{meter}</span></span>'
            f'<div class="num">{esc(ins.id)}</div>{months}<h3>{esc(ins.title)}</h3><p>{esc(ins.detail)}</p>{warn}</div>')


def goal_card(n: int, g: dict) -> str:
    ms = g.get("milestones") or {}
    quarters = "".join(f'<div><b>{esc(q)}</b>{esc(ms.get(q, "-"))}</div>' for q in ("Q1", "Q2", "Q3", "Q4"))
    based = ", ".join(g.get("based_on", []))
    return (f'<div class="goal"><h4>🎯 Goal {n}: {esc(g.get("goal"))}</h4>'
            f'<p style="color:#cfd3ea;margin:0">{esc(g.get("why"))}'
            f'{" <span class=badge style=--c:#7c5cff>from " + esc(based) + "</span>" if based else ""}</p>'
            f'<p style="margin:8px 0 0;color:#fff">👉 <b>This week:</b> {esc(g.get("first_step"))}</p>'
            f'<div class="q">{quarters}</div>'
            f'<p style="margin:10px 0 0;color:#9aa0bd;font-size:.85rem">📏 {esc(g.get("measure"))} &nbsp;|&nbsp; ⚠ {esc(g.get("risk"))}</p></div>')


def wrapped_cards(items: list[tuple[str, str, str]]) -> str:
    cells = "".join(f'<div style="background:{WRAP_COLORS[i % 4]}">{esc(a)}<b>{esc(b)}</b>{esc(c)}</div>'
                    for i, (a, b, c) in enumerate(items))
    return f'<div class="wrapped">{cells}</div>'


def footer() -> str:
    return (f'<div class="footer"><div class="walker">{cats.WALK}</div>Made with chai, late nights and 👀, '
            'submitted before the deadline (almost 🤣)</div>')


# ---------- charts ----------
def _base(chart: alt.Chart) -> alt.Chart:
    return chart.configure_view(strokeWidth=0).configure_axis(
        labelColor="#a3a8c3", titleColor="#a3a8c3", gridColor="rgba(255,255,255,0.06)", domain=False
    ).properties(background="transparent")


def intensity_heatmap(stats: dict) -> alt.Chart:
    rows = []
    for month, s in stats.items():
        for metric, label in (("records", "All records"), ("notes", "Journal entries"), ("events", "Calendar events"),
                              ("event_hours", "Hours"), ("amount_total", "Money spent")):
            rows.append({"month": month_label(month), "metric": label, "value": s[metric]})
    df = pd.DataFrame(rows)
    df = df[df.groupby("metric")["value"].transform("sum") > 0]  # drop rows with no data at all
    df["level"] = df.groupby("metric")["value"].transform(lambda v: v / v.max() if v.max() else 0)
    chart = alt.Chart(df).mark_rect(cornerRadius=6).encode(
        x=alt.X("month:O", title=None, sort=[month_label(m) for m in stats],
                axis=alt.Axis(labelAngle=0, labelExpr="split(datum.label, ' ')[0]")),
        y=alt.Y("metric:N", title=None, sort=["All records", "Hours", "Calendar events", "Journal entries", "Money spent"]),
        color=alt.Color("level:Q", scale=alt.Scale(range=["#16162a", "#5b45c9", "#b9a6ff"]), legend=None),
        tooltip=["month", "metric", alt.Tooltip("value:Q", format=",.1f")],
    ).properties(height=40 * df["metric"].nunique() + 70, width="container")
    return _base(chart)


def spend_chart(stats: dict) -> alt.Chart:
    df = pd.DataFrame([{"month": month_label(m), "amount": s["amount_total"]} for m, s in stats.items()])
    area = alt.Chart(df).mark_area(
        line={"color": "#2fd4b5", "strokeWidth": 3}, interpolate="monotone",
        color=alt.Gradient(gradient="linear", x1=1, x2=1, y1=1, y2=0,
                           stops=[alt.GradientStop(color="rgba(0,194,168,0.02)", offset=0),
                                  alt.GradientStop(color="rgba(0,194,168,0.5)", offset=1)]),
    ).encode(x=alt.X("month:O", title=None, sort=list(df["month"])), y=alt.Y("amount:Q", title="Total from CSV"),
             tooltip=["month", alt.Tooltip("amount:Q", format=",.0f")]).properties(height=200, width="container")
    return _base(area)


def insight_timeline(insights: list) -> alt.Chart | None:
    rows = []
    for ins in insights:
        if ins.retracted:
            continue
        label = KIND_STYLE.get(ins.kind, KIND_STYLE["pattern"])[0]
        name = f"{ins.id}  {ins.title}"
        name = name if len(name) <= 42 else name[:41] + "…"
        for m in ins.months:
            if len(m) >= 7:
                rows.append({"month": m[:7], "insight": name, "type": label})
    if not rows:
        return None
    df = pd.DataFrame(rows)
    months = [f"2026-{n:02d}" for n in range(1, 13)]
    years = sorted({r["month"][:4] for r in rows})
    if len(years) == 1:
        months = [f"{years[0]}-{n:02d}" for n in range(1, 13)]
    df["label"] = df["month"].map(month_label)
    order = list(dict.fromkeys(df["insight"]))
    chart = alt.Chart(df).mark_circle(size=320, opacity=.95, stroke="#09090f", strokeWidth=2).encode(
        x=alt.X("label:O", title=None, sort=[month_label(m) for m in months],
                scale=alt.Scale(domain=[month_label(m) for m in months]),
                axis=alt.Axis(labelAngle=0, labelExpr="split(datum.label, ' ')[0]")),
        y=alt.Y("insight:N", title=None, sort=order, axis=alt.Axis(labelLimit=280, labelFontSize=12)),
        color=alt.Color("type:N", scale=alt.Scale(domain=[v[0] for v in KIND_STYLE.values()],
                                                   range=[v[1] for v in KIND_STYLE.values()]),
                        legend=alt.Legend(orient="top", title=None, labelColor="#cfd3ea", symbolSize=140)),
        tooltip=["insight", "type", "label"],
    ).properties(height=44 * len(order) + 30)
    return _base(chart)


def topbar(ai_on: bool) -> str:
    chip = '<span class="chip">AI connected</span>' if ai_on else '<span class="chip off">AI key missing</span>'
    return f'<div class="topbar"><div class="brand"><div class="logo">{cats.PEEK}</div>Year in Review</div>{chip}</div>'


def sample_card() -> str:
    return """<div class="sample"><div class="tag">No data handy?</div><h4>Try a sample year</h4>
<p>Meet a made-up student's 2026: exams, an internship, three hackathons, too much Maggi, and one very
opinionated campus cat.</p>
<ul><li>journal_2026.md<span>journal</span></li><li>expenses_2026.csv<span>spending</span></li>
<li>calendar_2026.ics<span>calendar</span></li></ul></div>"""


def suggestions() -> str:
    qs = ["Which months drained me (or my team) most, and why?", "What changed after the summer?",
          "What keeps getting blocked or delayed?", "What should I stop doing next year?"]
    return '<div class="sugg-title">Try asking</div><div class="sugg">' + "".join(f"<div>{esc(q)}</div>" for q in qs) + "</div>"


def keep_stop(keep: list, stop: list) -> str:
    if not keep and not stop:
        return ""
    lk = "".join(f"<li>{esc(x)}</li>" for x in keep)
    ls = "".join(f"<li>{esc(x)}</li>" for x in stop)
    return (f'<div class="ks"><div><h5 style="color:#2fd4b5">Keep doing</h5><ul>{lk}</ul></div>'
            f'<div><h5 style="color:#ff6b9a">Stop doing</h5><ul>{ls}</ul></div></div>')


def next_card(title: str, text: str) -> str:
    return (f'<div class="nextcard"><div class="paw">🐾</div><div><b>{esc(title)}</b>'
            f'<span>{esc(text)}</span></div></div>')


def category_bars(counts: dict, title: str) -> alt.Chart:
    df = pd.DataFrame([{"value": k, "count": v} for k, v in counts.items()]).sort_values("count", ascending=False)
    chart = alt.Chart(df).mark_bar(cornerRadiusEnd=6, color="#8b6cff").encode(
        x=alt.X("count:Q", title=None), y=alt.Y("value:N", title=None, sort="-x", axis=alt.Axis(labelLimit=200)),
        tooltip=["value", "count"]).properties(height=max(90, 26 * len(df)), title=title, width="container")
    return _base(chart).configure_title(color="#cfd3ea", fontSize=13, anchor="start")


def numeric_line(series: dict, title: str) -> alt.Chart:
    df = pd.DataFrame([{"month": month_label(m), "value": v} for m, v in series.items()])
    chart = alt.Chart(df).mark_line(point=alt.OverlayMarkDef(size=60, color="#2fd4b5"), color="#2fd4b5",
                                    strokeWidth=3, interpolate="monotone").encode(
        x=alt.X("month:O", title=None, sort=list(df["month"]),
                axis=alt.Axis(labelAngle=0, labelExpr="split(datum.label, ' ')[0]")),
        y=alt.Y("value:Q", title=None), tooltip=["month", "value"]).properties(height=220, title=title, width="container")
    return _base(chart).configure_title(color="#cfd3ea", fontSize=13, anchor="start")
