"""
XMUM Landing Agent - web version.
Run locally:   pip install -r requirements.txt
               streamlit run app.py
Colours/theme: .streamlit/config.toml + the CSS block below.
"""
import json
import os
from datetime import date
from pathlib import Path

import streamlit as st

import tools

# On a hosting platform the key is stored as a "secret", not in the code
try:
    if "DEEPSEEK_API_KEY" in st.secrets:
        os.environ["DEEPSEEK_API_KEY"] = st.secrets["DEEPSEEK_API_KEY"]
except Exception:          # no secrets file when running locally - the environment variable is used
    pass

from agent import Agent, MissingKeyError  # noqa: E402  (import after the key is set)

st.set_page_config(page_title="XMUM Landing Agent", page_icon="🛬", layout="wide")

# ---------- look & feel ----------
# Full-page background video: static/hero.mp4 (+ static/hero_poster.jpg). Delete them for a plain dark background.
BG_VIDEO = (Path(__file__).parent / "static" / "hero.mp4").exists()

st.markdown("""
<style>
/* ---- page background: video + dark veil ---- */
html, body {background: #0A1730;}
.stApp {background: transparent !important;}
.bg-video {position: fixed; inset: 0; width: 100vw; height: 100vh; object-fit: cover; object-position: center 40%;
           z-index: -1; pointer-events: none;}
.bg-veil {position: fixed; inset: 0; z-index: -1; pointer-events: none;
          background: linear-gradient(180deg, rgba(8,18,38,.10) 0%, rgba(8,18,38,.18) 50%, rgba(8,18,38,.45) 100%);}
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stMainBlockContainer"] {background: transparent !important;}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {background: transparent;}
[data-testid="stSidebar"] {background: rgba(10,23,48,.70); z-index: 2;}
@media (prefers-reduced-motion: reduce) {.bg-video {display: none;}
  .stApp {background: #0A1730 url("app/static/hero_poster.jpg") center 40%/cover fixed;}}

/* ---- glass panels ---- */
.block-container {padding-top: 3.2rem; max-width: 1200px;}
/* no blur: the moving character stays sharp behind the panels */
.glass, [data-testid="stChatMessage"], [data-testid="stExpander"] details {
  background: rgba(10,23,48,.62) !important; border-radius: 14px;}
[data-testid="stChatMessage"] {padding: 14px 16px; border: 1px solid rgba(255,255,255,.07);}
.stButton button {background: rgba(19,40,74,.60);}
[data-testid="stTabs"] [role="tablist"] {background: rgba(10,23,48,.55); border-radius: 12px; padding: 0 10px;}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li {text-shadow: 0 1px 3px rgba(0,0,0,.6);}

.hero {color: #fff; border-radius: 18px; padding: 120px 30px 24px 30px; margin-bottom: 14px; position: relative;}
.hero h1 {color: #fff; font-size: 2.3rem; margin: 0 0 4px 0; padding: 0; text-shadow: 0 2px 12px rgba(0,0,0,.55);}
.hero p {margin: 0; opacity: .95; font-size: 1.05rem; text-shadow: 0 1px 8px rgba(0,0,0,.6);}
.chips {margin-top: 14px;}
.chip {display: inline-block; background: rgba(10,23,48,.55); border: 1px solid rgba(255,255,255,.22);
       border-radius: 999px; padding: 4px 12px; margin: 0 6px 6px 0; font-size: .85rem;}

/* ---- journey cards ---- */
.phase {font-weight: 700; color: #F4B266; margin: 18px 0 8px 0; font-size: 1.05rem;}
.card {background: rgba(19,40,74,.66); border-radius: 12px; padding: 12px 14px; margin-bottom: 4px;
       border: 1px solid rgba(255,255,255,.08); border-left: 6px solid #4A5A78;}
.card.done {border-left-color: #4FC3A1; opacity: .7;}
.card.ready {border-left-color: #5AB0FF;}
.card.locked {border-left-color: #4A5A78;}
.card.doing {border-left-color: #F4B266;}
.card.late {border-left-color: #FF6B6B;}
.card .t {font-weight: 600; color: #EAF1FB;}
.card .m {font-size: .82rem; color: #A9B6CC; margin-top: 3px;}
.badge {display: inline-block; font-size: .72rem; padding: 2px 8px; border-radius: 999px; margin-left: 6px; font-weight: 600;}
.b-late {background: rgba(255,107,107,.18); color: #FF9A9A;} .b-soon {background: rgba(244,178,102,.18); color: #F7C68E;}
.b-ok {background: rgba(90,176,255,.16); color: #9CCEFF;} .b-opt {background: rgba(255,255,255,.08); color: #A9B6CC;}
.src {font-size: .72rem; color: #9CCEFF; background: rgba(90,176,255,.14); border-radius: 6px; padding: 1px 6px;}
.stat {background: rgba(19,40,74,.66); border: 1px solid rgba(255,255,255,.08); border-radius: 14px; padding: 12px; text-align: center;}
.stat b {font-size: 1.6rem; color: #F4B266; display: block;}
.stat span {font-size: .8rem; color: #A9B6CC;}
/* phones held upright: show the WHOLE scene at the top, fill the rest with a blurred copy */
.bg-blur {display: none;}
@media (orientation: portrait) and (max-width: 820px) {
  .bg-blur {display: block; position: fixed; inset: -40px; z-index: -2; pointer-events: none;
            background: url("app/static/hero_poster.jpg") center/cover; filter: blur(26px) brightness(.7);}
  .bg-video {object-fit: contain; object-position: center top; height: auto; aspect-ratio: 16/9;}
  .bg-veil {background: linear-gradient(180deg, rgba(8,18,38,0) 0%, rgba(8,18,38,0) 56.25vw,
                                         rgba(8,18,38,.35) calc(56.25vw + 1px), rgba(8,18,38,.6) 100%);}
  .block-container {padding-top: 0 !important;}
  .hero {padding: calc(56.25vw + 14px) 4px 6px 4px; margin-bottom: 6px;}
  .hero h1 {font-size: 1.55rem;}
  .hero p {font-size: .92rem;}
  .chip {font-size: .75rem; padding: 3px 9px;}
}
</style>
""", unsafe_allow_html=True)

if BG_VIDEO:
    st.markdown('<video class="bg-video" autoplay muted loop playsinline poster="app/static/hero_poster.jpg">'
                '<source src="app/static/hero_mobile.mp4" type="video/mp4" media="(max-width: 820px)">'
                '<source src="app/static/hero.mp4" type="video/mp4"></video><div class="bg-blur"></div><div class="bg-veil"></div>',
                unsafe_allow_html=True)

# ---------- one private state per browser session ----------
if "store" not in st.session_state:
    st.session_state.store = {}          # profile, progress, drafts of THIS user only
    st.session_state.agent = Agent()
    st.session_state.chat = []
tools.SESSION_STATE.set(st.session_state.store)

PHASES = tools.KB_TASKS["phases"]

# ---------- sidebar ----------
with st.sidebar:
    st.markdown("### 🛬 My progress · 我的进度")
    demo = st.toggle("Demo date · 演示日期", help="Pretend today is another day to see deadline reminders.")
    tools.DEMO_TODAY.set(st.date_input("Today is", value=date.today()) if demo else None)

plan = json.loads(tools.get_plan())
rows = plan["plan"]
required = [r for r in rows if not r["optional"]]
done_n = sum(r["status"] == "done" for r in required)
urgent = sorted([r for r in rows if r["status"] != "done" and r["days_left"] is not None and r["days_left"] <= 3],
                key=lambda r: r["days_left"])

with st.sidebar:
    if not plan["arrival_date"]:
        st.info("Tell the agent your arrival date to build your plan.\n\n告诉 Agent 你的到校日期，就会生成个人清单。")
    else:
        st.caption(f"Arrival 到校 **{plan['arrival_date']}** · Today 今天 {plan['today']}")
        st.progress(done_n / len(required), text=f"{done_n} / {len(required)} required steps done")
        for r in urgent:
            if r["days_left"] < 0:
                st.error(f"Overdue {-r['days_left']}d · {r['title']}", icon="⚠️")
            else:
                st.warning(f"{r['days_left']}d left · {r['title']}", icon="⏰")
        nxt = [r for r in rows if r["can_start_now"]][:3]
        if nxt:
            st.markdown("**Next up · 接下来**")
            for r in nxt:
                st.markdown(f"🟢 {r['title']}")

    drafts = st.session_state.store.get("drafts", [])
    if drafts:
        with st.expander(f"✉️ Email drafts · 邮件草稿 ({len(drafts)})"):
            st.caption("Not sent. Copy and send from your SCHOOL email. 未发送，请用学校邮箱发送。")
            for d in reversed(drafts):
                st.code(f"To: {d['to']}\nSubject: {d['subject']}\n\n{d['body']}", language=None, wrap_lines=True)

    st.divider()
    if st.button("🔄 Start over · 重新开始", use_container_width=True):
        st.session_state.clear()
        st.rerun()

# ---------- hero ----------
st.markdown(f"""
<div class="hero">
  <h1>🛬 XMUM Landing Agent</h1>
  <p>Your step-by-step guide to settling in at Xiamen University Malaysia · 厦马新生落地助手</p>
  <div class="chips">
    <span class="chip">🗺️ {len(rows)} steps in the right order</span>
    <span class="chip">⏰ deadline reminders</span>
    <span class="chip">🔗 official sources</span>
    <span class="chip">✉️ email drafts</span>
    <span class="chip">🌏 any language</span>
  </div>
</div>
""", unsafe_allow_html=True)

tab_chat, tab_journey, tab_guide, tab_office = st.tabs(
    ["💬 Ask the agent · 问助手", "🗺️ My journey · 我的路线", "📚 Campus guide · 校园指南", "🏢 Offices · 办公室"])

# ---------- tab 1: chat ----------
with tab_chat:
    SUGGESTIONS = ["✈️ I arrive on 4 Jan 2027. What first?", "📍 我已经报到了，下一步做什么？",
                   "📦 快递怎么取？", "✉️ Help me email ISAO about my medical check-up"]
    prompt = None
    if not st.session_state.chat:
        st.markdown("##### Try one · 试试这些问题")
        cols = st.columns(2)
        for col, s in zip(cols * 2, SUGGESTIONS):
            if col.button(s, use_container_width=True):
                prompt = s[2:].strip()

    for m in st.session_state.chat:
        with st.chat_message(m["role"], avatar="🧑‍🎓" if m["role"] == "user" else "🛬"):
            st.markdown(m["content"])
            if m.get("steps"):
                with st.expander(f"🔍 How the agent worked · 思考过程 ({len(m['steps'])} steps)"):
                    for s in m["steps"]:
                        st.markdown(f"**{s['step']}.** `{s['tool']}` {json.dumps(s['args'], ensure_ascii=False)}")

typed = st.chat_input("Ask anything · 用任何语言提问…")
prompt = typed or prompt

if prompt:
    with tab_chat:
        st.session_state.chat.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🧑‍🎓"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="🛬"):
            steps = []
            with st.status("Thinking · 思考中…", expanded=True) as status:
                def on_step(step, name, args, result):
                    steps.append({"step": len(steps) + 1, "tool": name, "args": args})
                    status.write(f"🔧 `{name}` {json.dumps(args, ensure_ascii=False)}")
                try:
                    answer = st.session_state.agent.ask(prompt, on_step=on_step)
                    status.update(label=f"Done · 完成 ({len(steps)} tool calls)", state="complete", expanded=False)
                except MissingKeyError as e:
                    status.update(label="API key missing", state="error")
                    answer = f"⚠️ {e}"
                except Exception as e:
                    status.update(label="Error", state="error")
                    answer = f"⚠️ Sorry, something went wrong: `{e}`. Please try again."
            st.session_state.chat.append({"role": "assistant", "content": answer, "steps": steps})
    st.rerun()   # refresh progress, journey and drafts


# ---------- tab 2: journey ----------
def card_html(r):
    if r["status"] == "done":
        cls, state = "done", "✅ Done"
    elif r["status"] == "doing":
        cls, state = "doing", "⏳ In progress"
    elif r["can_start_now"]:
        cls, state = "ready", "🟢 Can start now"
    else:
        cls, state = "locked", "🔒 After: " + ", ".join(tools.TASKS[w]["title"] for w in r["waiting_for"])
    badge = ""
    if r["deadline"] and r["status"] != "done":
        if r["days_left"] < 0:
            cls, badge = "late", f"<span class='badge b-late'>overdue · {r['deadline']}</span>"
        elif r["days_left"] <= 3:
            badge = f"<span class='badge b-soon'>{r['days_left']}d left · {r['deadline']}</span>"
        else:
            badge = f"<span class='badge b-ok'>due {r['deadline']}</span>"
    if r["optional"]:
        badge += "<span class='badge b-opt'>optional</span>"
    return f"<div class='card {cls}'><div class='t'>{r['title']}{badge}</div><div class='m'>{state}</div></div>"


with tab_journey:
    if not plan["arrival_date"]:
        st.info("💬 Tell the agent your arrival date first (e.g. *I arrive on 4 Jan 2027*) — deadlines will appear here.\n\n"
                "先在“问助手”里告诉 Agent 你的到校日期，这里就会显示截止日期。")
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"<div class='stat'><b>{done_n}/{len(required)}</b><span>required steps done · 已完成</span></div>",
                unsafe_allow_html=True)
    c2.markdown(f"<div class='stat'><b>{sum(r['can_start_now'] for r in rows)}</b><span>can start now · 现在可办</span></div>",
                unsafe_allow_html=True)
    c3.markdown(f"<div class='stat'><b>{len(urgent)}</b><span>urgent / overdue · 紧急</span></div>", unsafe_allow_html=True)

    for phase, label in PHASES.items():
        st.markdown(f"<div class='phase'>{label}</div>", unsafe_allow_html=True)
        kb_order = list(tools.TASKS)
        for r in sorted([r for r in rows if r["phase"] == phase], key=lambda r: kb_order.index(r["id"])):
            left, right = st.columns([6, 1], vertical_alignment="center")
            left.markdown(card_html(r), unsafe_allow_html=True)
            if r["status"] != "done":
                if right.button("Done ✓", key=f"done_{r['id']}", use_container_width=True):
                    tools.update_task(r["id"], "done")
                    st.rerun()
            elif right.button("Undo", key=f"undo_{r['id']}", use_container_width=True):
                tools.update_task(r["id"], "todo")
                st.rerun()

# ---------- tab 3: guides ----------
with tab_guide:
    st.caption("Quick tips from official sources, students and community guides · 官方资料、学生经验与社区攻略")
    guides = tools.KB_GUIDES["guides"]
    icons = {"parcels": "📦", "food_delivery": "🍜", "shopping": "🛒", "money_payments": "💳", "campus_systems": "💻",
             "library": "📖", "sports": "🏸", "hostel_life": "🏠", "health": "🩺", "emergency": "🚨"}
    cols = st.columns(2)
    for i, g in enumerate(guides):
        with cols[i % 2].expander(f"{icons.get(g['id'], '📌')}  {g['title']}"):
            st.markdown(f"<span class='src'>source: {g.get('source_type', 'official')}</span>", unsafe_allow_html=True)
            st.write(g["content"])
            for link in g["links"]:
                st.markdown(f"🔗 [{link}]({link})")

# ---------- tab 4: offices ----------
with tab_office:
    st.info(tools.KB_GUIDES["office_tips"], icon="💡")
    st.dataframe([{"Office": name, "Where": o["where"], "Hours": o["hours"], "Contact": o["email"]}
                  for name, o in tools.KB_GUIDES["offices"].items()],
                 hide_index=True, use_container_width=True)
