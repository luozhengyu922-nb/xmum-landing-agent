"""
Tools for the XMUM Landing Agent.
Plain Python functions: the AI model decides WHEN to call them, this file decides WHAT they do.
They are kept separate from agent.py so they can be tested without calling the AI (see tests/).
"""
import json
import os
import re
from contextvars import ContextVar
from datetime import date, datetime, timedelta
from pathlib import Path

BASE = Path(__file__).parent
KB_TASKS = json.loads((BASE / "knowledge" / "tasks.json").read_text(encoding="utf-8"))
KB_GUIDES = json.loads((BASE / "knowledge" / "guides.json").read_text(encoding="utf-8"))
TASKS = {t["id"]: t for t in KB_TASKS["tasks"]}
DATA_DIR = BASE / "data"
STATE_FILE = DATA_DIR / "state.json"

STATUSES = ["todo", "doing", "done", "blocked"]

# Web version: each browser session gets its own state dict (so users never see each other's data).
# Command-line version: SESSION_STATE stays None and state is saved to data/state.json.
SESSION_STATE: ContextVar[dict | None] = ContextVar("SESSION_STATE", default=None)
DEMO_TODAY: ContextVar[date | None] = ContextVar("DEMO_TODAY", default=None)


# ---------------- helpers ----------------
def today() -> date:
    """Real date, or a fake one for demos (web: demo date picker; command line: set AGENT_TODAY=2027-01-05)"""
    if DEMO_TODAY.get():
        return DEMO_TODAY.get()
    fake = os.getenv("AGENT_TODAY")
    return date.fromisoformat(fake) if fake else date.today()


def _load_state() -> dict:
    session = SESSION_STATE.get()
    if session is not None:
        session.setdefault("profile", {})
        session.setdefault("progress", {})
        session.setdefault("drafts", [])
        return session
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"profile": {}, "progress": {}}


def _save_state(state: dict) -> None:
    session = SESSION_STATE.get()
    if session is not None:
        session.update(state)
        return
    DATA_DIR.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def add_working_days(start: date, n: int) -> date:
    """Add n Mon-Fri days. NOTE: Malaysian public holidays are not handled yet."""
    d = start
    while n > 0:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def deadline_for(task: dict, profile: dict) -> date | None:
    """Deadline from the task's rule and the student's dates (arrival / semester_start / pass_expiry)."""
    rule = task.get("deadline")
    if not rule:
        return None
    anchor = profile.get(rule["anchor"] + ("_date" if rule["anchor"] == "arrival" else ""))
    if not anchor:
        return None
    start = date.fromisoformat(anchor)
    if rule["direction"] == "before":
        return start - timedelta(days=rule["days"])
    if rule["unit"] == "working":
        return add_working_days(start, rule["days"])
    return start + timedelta(days=rule["days"])


def _order_tasks() -> list[str]:
    """Topological sort: a task always comes after the tasks it depends on."""
    done, order = set(), []
    remaining = list(TASKS)
    while remaining:
        ready = [t for t in remaining if all(d in done for d in TASKS[t]["depends_on"])]
        if not ready:  # circular dependency - should never happen
            order += remaining
            break
        for t in ready:
            order.append(t)
            done.add(t)
            remaining.remove(t)
    return order


# ---------------- tools ----------------
def save_profile(arrival_date: str, nationality: str = "", level: str = "", notes: str = "",
                 semester_start: str = "", pass_expiry: str = "") -> str:
    """Store only what is needed for planning. Never store passport numbers or IDs."""
    for name, value in [("arrival_date", arrival_date), ("semester_start", semester_start), ("pass_expiry", pass_expiry)]:
        if value:
            try:
                date.fromisoformat(value)
            except ValueError:
                return f"ERROR: {name} must be YYYY-MM-DD"
    if not arrival_date:
        return "ERROR: arrival_date is required"
    if re.search(r"\d{6,}", notes + nationality + level):
        return "REFUSED: looks like an ID/passport/phone number. Do not store personal identifiers."
    state = _load_state()
    state["profile"] = {"arrival_date": arrival_date, "nationality": nationality, "level": level, "notes": notes,
                        "semester_start": semester_start, "pass_expiry": pass_expiry}
    _save_state(state)
    return f"Profile saved: {state['profile']}"


def get_profile() -> str:
    p = _load_state()["profile"]
    return json.dumps(p, ensure_ascii=False) if p else "NO PROFILE YET - ask the student for their arrival date."


def get_plan() -> str:
    """Personal checklist in the right order, with status, deadlines and what blocks each task."""
    state = _load_state()
    profile = state["profile"]
    progress, now, rows = state["progress"], today(), []
    for tid in _order_tasks():
        t = TASKS[tid]
        status = progress.get(tid, {}).get("status", "todo")
        waiting = [d for d in t["depends_on"] if progress.get(d, {}).get("status") != "done"]
        dl = deadline_for(t, profile)
        rows.append({
            "id": tid, "category": t["category"], "phase": t.get("phase"), "title": t["title"], "status": status,
            "optional": t.get("optional", False),
            "can_start_now": status != "done" and not waiting,
            "waiting_for": waiting,
            "deadline": dl.isoformat() if dl else None,
            "days_left": (dl - now).days if dl else None,
        })
    return json.dumps({"today": now.isoformat(), "arrival_date": profile.get("arrival_date"),
                       "semester_start": profile.get("semester_start") or None,
                       "pass_expiry": profile.get("pass_expiry") or None, "plan": rows}, ensure_ascii=False)


def get_task(task_id: str) -> str:
    t = TASKS.get(task_id)
    if not t:
        return f"ERROR: unknown task_id. Valid ids: {list(TASKS)}"
    return json.dumps(t, ensure_ascii=False)


def update_task(task_id: str, status: str, note: str = "") -> str:
    if task_id not in TASKS:
        return f"ERROR: unknown task_id. Valid ids: {list(TASKS)}"
    if status not in STATUSES:
        return f"ERROR: status must be one of {STATUSES}"
    state = _load_state()
    state["progress"][task_id] = {"status": status, "note": note, "updated": today().isoformat()}
    _save_state(state)
    unlocked = [t for t, v in TASKS.items() if task_id in v["depends_on"]] if status == "done" else []
    return f"Updated {task_id} -> {status}. Tasks that depend on it: {unlocked}"


def check_deadlines() -> str:
    """Overdue tasks and tasks due within 3 days (only tasks not done yet)."""
    plan = json.loads(get_plan())
    if not plan["arrival_date"]:
        return "NO ARRIVAL DATE - cannot compute deadlines."
    urgent = [r for r in plan["plan"] if r["status"] != "done" and r["days_left"] is not None and r["days_left"] <= 3]
    if not urgent:
        return "No urgent deadlines."
    return json.dumps(sorted(urgent, key=lambda r: r["days_left"]), ensure_ascii=False)


def list_guides() -> str:
    return json.dumps([{"id": g["id"], "title": g["title"], "status": g["status"]} for g in KB_GUIDES["guides"]],
                      ensure_ascii=False)


def read_guide(guide_id: str) -> str:
    for g in KB_GUIDES["guides"]:
        if g["id"] == guide_id:
            return json.dumps(g, ensure_ascii=False)
    return "ERROR: unknown guide_id. Call list_guides first."


def list_offices() -> str:
    return json.dumps({"tips": KB_GUIDES["office_tips"], "offices": KB_GUIDES["offices"]}, ensure_ascii=False, indent=1)


def draft_email(to: str, subject: str, body: str) -> str:
    """Save a draft. It is NOT sent - the student reviews it and sends it from their school email."""
    text = f"To: {to}\nSubject: {subject}\n\n{body}"
    session = SESSION_STATE.get()
    if session is not None:                      # web: keep in the session, shown in the page
        _load_state()["drafts"].append({"to": to, "subject": subject, "body": body})
        return "Draft saved in the 'Email drafts' panel (not sent):\n" + text
    drafts = DATA_DIR / "drafts"
    drafts.mkdir(parents=True, exist_ok=True)
    path = drafts / f"{datetime.now():%Y%m%d-%H%M%S}.txt"
    path.write_text(text, encoding="utf-8")
    return f"Draft saved to data/drafts/{path.name} (not sent):\n" + text


REGISTRY = {f.__name__: f for f in [save_profile, get_profile, get_plan, get_task, update_task,
                                    check_deadlines, list_guides, read_guide, list_offices, draft_email]}
