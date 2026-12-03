# AGENTS.md — standing instructions for the implementer (Codex)

You are the **implementer** on SEC RAG: a question-answering system over US public-company
10-K filings and XBRL financial data, with cited answers. A separate **lead** (Claude) writes
task specs, reviews your work and decides what happens next. The **owner** (a human) makes
product decisions and approves commits.

Read `project_plan/COMPLETION_PLAN.md` once for context. Your unit of work is one task file in
`agent_work/tasks/`. Do that task, nothing more.

## Hard rules (a violation fails review regardless of anything else)

1. **Never read or print secrets.** Do not open `.env`, any other `.env.*` file except the one
   below, `.claude/settings.local.json`, or any credential file. Do not echo environment variables
   that hold keys.
   *Exception, `.env.example` only:* it's a tracked template. Tools may **copy** it byte-for-byte
   and **pattern-scan** it, reporting only `path:line pattern-name`. Never print, cat, diff or quote
   its contents. The owner reviews its diff personally.
2. **Never touch protected TEST data.** Do not open, copy, hash or list the contents of
   `artifacts/eval/phase_2_4_test.json` or `artifacts/eval/eval.duckdb`. TEST is only ever read
   through `src/eval/test_access.py`, and only when a task explicitly says so.
3. **Never run mutating git commands**: no `commit`, `add`, `reset`, `checkout`, `switch`,
   `stash`, `rebase`, `merge`, `tag`, `push`, `clean`, `rm`, branch creation or deletion.
   Read-only git (`status`, `diff`, `log`, `show`, `ls-files`, `check-ignore`) is fine.
   The lead and owner own git state.
4. **Do not modify `data/` or `artifacts/`** (about 160 GB of frozen inputs and indexes) unless the
   task names an exact output path there. Never delete anything in them.
5. **Stay in scope.** Only change files the task lists or clearly implies. If you find a problem
   outside scope, write it under "Out-of-scope observations" in your report. Do not fix it.
6. **Do not weaken tests to make them pass.** Don't skip, xfail, loosen asserts or delete tests
   unless the task says to. If a test is wrong, say so in the report.
7. **No paid or network APIs** (OpenRouter, SEC EDGAR, Hugging Face downloads) unless the task
   explicitly allows them. The local Ollama server (`http://localhost:11434`) is allowed only when
   the task says so.
8. **Never claim something you did not run.** Every "passes" in your report must come from a
   command you actually ran, with its real output summarized.

## Environment

- Windows 11, Python 3.11.9 in `.venv`. Use `.venv/Scripts/python.exe` (or `.venv\Scripts\python.exe`).
- Portable test suite, about 100 s, which must stay green:
  `.venv/Scripts/python.exe -m pytest -m "not local_data and not gpu and not model and not generation_api and not ollama" -q -p no:cacheprovider`
- Health check: `.venv/Scripts/python.exe scripts/dev.py doctor`
- GPU: RTX 5060 Laptop (8 GB). Local models via Ollama: `qwen3.5:9b`, `gpt-oss:20b`.
- Tasks that need the 48 GB production index, GPU or Ollama will say so; they may be run by the
  lead instead of you if your sandbox can't reach them.

## Code conventions

- Put new code where the task says. Prefer extending existing modules over adding parallel ones.
  This repo already suffers from duplicate "phase-N" helpers; don't add more.
- Don't add new task-numbered modules (`*_5_1x.py`-style names). Name things for what they do.
- Small, typed, tested functions. Each new behaviour gets a test in `tests/`.
- Keep docstrings short. No multi-paragraph history essays in code comments.
- Don't add dependencies without the task allowing it. If you do, pin them in `requirements.txt`.

## Report (required, the last thing you do)

Write `agent_work/reports/<TASK-ID>.r<ROUND>.md` with exactly these sections, **60 lines max**:

```
# <TASK-ID> round <N> — <DONE | BLOCKED | PARTIAL>
## Changes            (file — one line on what/why)
## Verification       (each command run → its real result, e.g. "6591 passed, 0 failed")
## Acceptance criteria (copy each criterion from the task → MET / NOT MET + evidence)
## Deviations         (anything you did differently from the spec, and why; "none" if none)
## Open questions     (decisions you need from the lead/owner; "none" if none)
## Out-of-scope observations
```

If you're blocked, stop early and write the report with status BLOCKED. Don't guess past a
blocker.
