# Agent loop protocol

```
 owner ──decisions──▶ lead (Claude) ──task spec──▶ implementer (Codex)
   ▲                     │   ▲                          │
   │                     │   └──── report + diff ───────┘
   └──commit approval────┘ review: PASS → commit │ CHANGES → next round (max 3) │ ESCALATE → owner
```

## One task, end to end

1. **Spec.** The lead writes `tasks/<ID>_<slug>.md` from `templates/task.md`. One task fits one
   review sitting: roughly ≤ 400 changed lines, one concern.
2. **Implement.** Run `python agent_work/run_codex.py <ID>`. This calls `codex exec` headlessly in
   the `workspace-write` sandbox. Codex reads `AGENTS.md` plus the task and writes
   `reports/<ID>.r1.md`.
   (Manual alternative: open Codex and say *"Execute agent_work/tasks/<file> per AGENTS.md, round 1."*)
3. **Review.** The lead reads the diff and report, **re-runs the verification**, and writes
   `reviews/<ID>.r1.md` with a verdict:
   - `PASS`: commit on the task branch (owner approval), update `STATUS.md`.
   - `CHANGES`: numbered findings. Run `python agent_work/run_codex.py <ID> --round 2`, and
     Codex fixes exactly those.
   - `ESCALATE`: needs an owner decision, or the task failed 3 rounds. Stop and ask.
4. **Close.** Update one row in `STATUS.md`. No other bookkeeping.

## Loop rules

- **Max 3 rounds** per task, then escalate. Don't let a task thrash. (The previous attempt at
  this project ran 20+ repair/gate cycles on one subsystem; that is the failure mode to avoid.)
- **The metric decides** (Phase 1 onward): the DEV end-to-end evaluator. A change that doesn't
  move it, or protect it, doesn't ship.
- **Fresh eyes on generalization:** never tune a rule or prompt and then grade it on the same
  examples. Keep a held-out slice.
- Heavy runs (48 GB index, GPU, Ollama) may be run by the lead outside the Codex sandbox; the
  task says which.

## Layout

| Path | Owner | Committed |
|---|---|---|
| `tasks/` | lead | yes |
| `reports/` | Codex | yes |
| `reviews/` | lead | yes |
| `runs/` | driver (raw Codex logs) | no (ignored) |
| `STATUS.md` | lead | yes |
