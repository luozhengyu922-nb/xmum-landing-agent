# XMUM Landing Agent

An AI agent that walks new international students at Xiamen University Malaysia (XMUM) through their first weeks: in the right order, on time, with sources.

**Live app:** https://xmum-landing-agent.streamlit.app

Built for the XMUM AI Agent Innovation Competition 2026.

## The problem

A new international student has about 17 things to do in the first weeks, and they depend on each other: the student pass needs the medical screening, and a local bank account needs the student pass. Some deadlines are strict: report to ISAO within 1 working day of arrival, and finish the EMGS medical screening within 7 working days. The information exists, but it is spread across the university website, a PDF handbook, WeChat groups and advice from seniors, and none of them gives the order or reminds you of deadlines.

## What the agent does

- **Plans the order.** Builds a personal checklist from the arrival date and the dependencies between tasks.
- **Tracks deadlines.** Counts working days and warns before anything is overdue.
- **Answers with sources.** Official information links to official pages; student experience is labelled as a tip; conflicting rules are flagged "confirm with ISAO".
- **Drafts emails.** Picks the right office and writes a draft. It never sends anything: the student sends it from their school email.
- **Any language.** Replies in the language the student writes in.

## How it works

```
Student (web or phone)
   → Streamlit web app (each visitor's data stays in their own session)
      → Agent loop: the DeepSeek model chooses a tool → Python runs it → the result goes back → repeat
         → 10 tools over a knowledge base (17 tasks, 10 campus guides, office directory)
```

- `agent.py` – the agent loop, tool descriptions and system prompt. The reply language is detected in code for every message.
- `tools.py` – the 10 tools: profile, personal plan (topological sort of task dependencies), task details, progress updates, deadline check (working days), campus guides, office directory, email drafts.
- `app.py` – the web interface: chat, "My journey" checklist, campus guide, offices.
- `knowledge/tasks.json` – the landing tasks: steps, documents, where to go, dependencies, deadline rules and sources.
- `knowledge/guides.json` – campus guides (parcels, food, shopping, payments, school systems, library, sports, hostel life, health, emergency) and office contacts.
- `tests/test_tools.py` – 15 automated tests.

The agent uses any OpenAI-compatible API, so the model provider can be changed by editing two lines in `agent.py`.

## Run it locally

```
pip install -r requirements.txt
# Windows: setx DEEPSEEK_API_KEY "your key"   (then open a new terminal)
# macOS/Linux: export DEEPSEEK_API_KEY="your key"
streamlit run app.py
```

Command-line version: `python agent.py`. Demo a different "today" (to see deadline alerts): use the "Demo date" switch in the web app, or set `AGENT_TODAY=2027-01-20` for the command line.

Run the tests (no API key needed):

```
python -m unittest discover tests -v
```

## Privacy and safety

- No login and no personal identifiers: the agent refuses to store anything that looks like a passport, ID or phone number.
- Each web visitor's profile and progress live only in their own browser session.
- It never logs into or reads university systems; it only links to public pages.
- Emails are drafts only.
- When the knowledge base has no verified answer, the agent says so instead of guessing.

## Knowledge sources

Official: XMUM International Students Guidelines, XMUM International Student Handbook (March 2025), EMGS guidelines, Immigration Department (MDAC), KLIA Transit / ERL, telco and Touch 'n Go pages. Each task in `knowledge/tasks.json` lists its sources.

Student experience: the author's own experience as an XMUM international student, and student-run community guides. These are labelled as tips, not rules.

## Tools used (disclosure)

- **Runs the agent:** DeepSeek model (`deepseek-flash`) via the OpenAI Python SDK; Python; Streamlit; Streamlit Community Cloud; GitHub.
- **Helped build it:** Claude (Anthropic) was used as an AI assistant for writing and testing code, organising the knowledge base and drafting the presentation.
- **Author's own contribution:** choosing the problem and its scope from personal experience, the student-experience knowledge, feature decisions, testing with real questions, and deployment.

## Known limitations and next steps

- Malaysian public holidays are not yet counted in the working-day deadlines.
- Some items are marked "verify" and should be confirmed with ISAO (for example, when exactly the passport is collected).
- Not yet covered: medical insurance details and a packing list.
- Rules change: the JSON knowledge files need a yearly review.
