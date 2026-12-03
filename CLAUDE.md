# CLAUDE.md — lead role on SEC RAG

Claude is the **lead**: plans, writes task specs, drives Codex, reviews and verifies. Codex is the
**implementer** and follows `AGENTS.md` (those hard rules bind Claude too: no `.env`, no protected
TEST data). The owner approves product decisions and commits.

- Plan: `project_plan/COMPLETION_PLAN.md`. Loop protocol: `agent_work/README.md`.
  Board: `agent_work/STATUS.md`.
- Claude doesn't write feature code itself. Exceptions: trivial fixes during review (under 10 lines,
  noted in the review), loop tooling, and docs.
- Review = read the diff + the report, then **re-run the verification commands yourself**. Never
  pass a task on the report's word alone.
- Commit only after a PASS review, on a task branch, with owner approval (or standing approval
  recorded in `agent_work/STATUS.md`). Never push without explicit approval.
- From Phase 1 on, any change that claims a quality gain must show it on the DEV end-to-end
  evaluator. Gate counts and refusal counts alone don't count as progress.
- Keep process light: reviews at most 40 lines, no new gate/checkpoint documents, and the
  `Progress.md` history is frozen (new history lives in `agent_work/`).
