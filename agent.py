"""
XMUM Landing Agent - helps new international students settle in, step by step.
Run:  pip install openai
      set DEEPSEEK_API_KEY=your_key      (or setx once, see README)
      python agent.py
Demo a different day:  set AGENT_TODAY=2027-02-20
"""
import json
import os
from openai import OpenAI
import tools

MODEL = "deepseek-flash"
_client = None


class MissingKeyError(RuntimeError):
    pass


def get_client() -> OpenAI:
    """Create the API client the first time it is needed, with a clear message if the key is missing."""
    global _client
    if _client is None:
        key = os.getenv("DEEPSEEK_API_KEY")
        if not key:
            raise MissingKeyError("没有找到 DEEPSEEK_API_KEY / DEEPSEEK_API_KEY not found. "
                                  "Run: setx DEEPSEEK_API_KEY \"your key\" , then open a NEW cmd window.")
        _client = OpenAI(api_key=key, base_url="https://api.deepseek.com")
    return _client
EXTRA = {"thinking": {"type": "disabled"}}   # "enabled" = smarter but more tokens


def fn(name, desc, props=None, required=None):
    """Small helper to describe a tool to the model."""
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props or {}, "required": required or []}}}


S = {"type": "string"}
TOOLS = [
    fn("save_profile", "Save the student's dates (YYYY-MM-DD) and basic info. Always pass ALL known fields again, "
       "because this overwrites the profile. Never pass passport/ID numbers.",
       {"arrival_date": S, "nationality": S, "level": {"type": "string", "description": "undergraduate/postgraduate/foundation"},
        "notes": S, "semester_start": {"type": "string", "description": "first day of semester, if known"},
        "pass_expiry": {"type": "string", "description": "student pass expiry date, if known (for renewal reminders)"}},
       ["arrival_date"]),
    fn("get_profile", "Get the saved student profile."),
    fn("get_plan", "Get the student's personal checklist in the correct order, with status, deadlines and blockers."),
    fn("get_task", "Get full details of one task: steps, documents, where to go, tips, official sources.",
       {"task_id": S}, ["task_id"]),
    fn("update_task", "Update a task's status when the student reports progress.",
       {"task_id": S, "status": {"type": "string", "enum": tools.STATUSES}, "note": S}, ["task_id", "status"]),
    fn("check_deadlines", "List overdue tasks and tasks due within 3 days."),
    fn("list_guides", "List quick-tip guides (parcels, food, shopping, money, school systems, library, gym/sports, hostel, health, emergency)."),
    fn("read_guide", "Read one guide.", {"guide_id": S}, ["guide_id"]),
    fn("list_offices", "List XMUM offices and their emails."),
    fn("draft_email", "Save an email draft for the student to review and send themselves.",
       {"to": S, "subject": S, "body": S}, ["to", "subject", "body"]),
]

def system_prompt() -> str:
    return f"""You are the XMUM Landing Agent, helping NEW international students at Xiamen University Malaysia settle in.
Today is {tools.today().isoformat()}.

How you work:
1. If there is no profile, ask for the arrival date (planned or actual) and save it. Do not ask for passport numbers or IDs.
2. Use get_plan to decide what the student should do NEXT. Respect dependencies (waiting_for) and deadlines.
   Always mention overdue or urgent items first (check_deadlines).
3. For any task, use get_task and answer ONLY from its content. Give steps, documents to bring and where to go,
   and include the official source link(s).
   Tasks with "optional": true can be skipped - say so. If semester_start or pass_expiry is missing, those deadlines cannot be computed:
   ask for the date when relevant (fees, visa renewal).
4. 'community_tips' come from unofficial guides or students: label them as student tips, not rules.
   If a tip starts with 'verify:' say clearly it must be confirmed with ISAO or the provider.
5. If the knowledge base has no answer, or a guide has status 'draft', say you don't have verified information.
   Never guess rules, fees, deadlines or locations, and do not add 'usually'/'通常' details that are not in the data. Suggest the right office (list_offices) and offer to draft an email.
6. When the student says something is finished, update_task, then tell them what is unlocked next.
7. Emails are only drafts; the student sends them from their SCHOOL email. Offices are closed on weekends and public holidays.
LANGUAGE: write the WHOLE reply (including labels like "student tip") in the same language as the student's latest message,
any language. Do not mix in other languages, except official names: keep names such as ISAO, EMGS, MDAC, B1-104 in English
(in a non-English reply, add the English name in brackets after the translation) so students can find them on signs and websites.
Be concise and friendly; use short numbered steps."""


class Agent:
    def __init__(self):
        self.messages = [{"role": "system", "content": system_prompt()}]   # memory for this session

    def ask(self, text: str, max_steps: int = 8, on_step=None) -> str:
        """on_step(step, tool_name, args, result) is called after each tool call (the web page uses it)."""
        self.messages[0] = {"role": "system", "content": system_prompt()}  # keep 'today' up to date
        lang = reply_language(text)
        self.messages.append({"role": "user", "content": f"{text}\n\n[Reply in {lang}, even if earlier messages used another language.]"})
        for step in range(1, max_steps + 1):
            msg = get_client().chat.completions.create(model=MODEL, messages=self.messages, tools=TOOLS,
                                                 extra_body=EXTRA).choices[0].message
            self.messages.append(msg)
            if not msg.tool_calls:
                return msg.content
            for call in msg.tool_calls:
                try:
                    args = json.loads(call.function.arguments or "{}")
                    result = tools.REGISTRY[call.function.name](**args)
                except Exception as e:                    # never crash: tell the model what went wrong
                    args, result = locals().get("args", {}), f"ERROR: {e}"
                (on_step or _print_step)(step, call.function.name, args, result)
                self.messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        return "Sorry, that took too many steps. Please try a simpler question."


def reply_language(text: str) -> str:
    """Decide the reply language from the student's message itself (small models tend to stick to the earlier language)."""
    cjk = sum('\u4e00' <= c <= '\u9fff' for c in text)
    letters = sum(c.isascii() and c.isalpha() for c in text)
    if cjk and cjk >= letters / 4:
        return "Chinese (Simplified)"
    if letters and all(ord(c) < 0x250 for c in text if c.isalpha()) and cjk == 0:
        return "English (or the Latin-script language this message is written in, e.g. Malay or Indonesian)"
    return "the same language as this message"


def _print_step(step, name, args, result):
    print(f"  [step {step}] {name}({args})")


if __name__ == "__main__":
    print("XMUM Landing Agent  (type 'q' to quit)")
    try:
        get_client()
    except MissingKeyError as e:
        raise SystemExit(str(e))
    agent = Agent()
    print("\n" + agent.ask("Greet me briefly in both English and Chinese, say I can use any language, then tell me what to do next."))
    while True:
        q = input("\nYou: ").strip()
        if q.lower() in ("q", "quit", "exit"):
            break
        if q:
            print("\nAgent: " + agent.ask(q))
