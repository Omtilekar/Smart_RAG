"""Run one round of an agent_work task through Codex, headlessly.

    python agent_work/run_codex.py P0-01              # round 1
    python agent_work/run_codex.py P0-01 --round 2    # fix round: Codex also reads reviews/P0-01.r1.md
    python agent_work/run_codex.py P0-01 --dry-run    # print the prompt and command only

Codex runs in the workspace-write sandbox (no network unless --network) and writes its report to
agent_work/reports/<ID>.r<N>.md. Raw event logs go to agent_work/runs/ (git-ignored).
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "agent_work"
MAX_ROUNDS = 3
# The user-level ~/.codex/config.toml names a model this ChatGPT account can't use; pin a listed one
# here (see `codex debug models`) so the loop doesn't depend on global config. Override with --model.
DEFAULT_MODEL = "gpt-6-astra"


def find_task(task_id: str) -> Path:
    hits = sorted((WORK / "tasks").glob(f"{task_id}_*.md")) + sorted((WORK / "tasks").glob(f"{task_id}.md"))
    if len(hits) != 1:
        sys.exit(f"expected exactly one task file for {task_id!r} in agent_work/tasks, found {[h.name for h in hits]}")
    return hits[0]


def build_prompt(task_id: str, task: Path, rnd: int) -> str:
    rel = task.relative_to(ROOT).as_posix()
    lines = [
        f"You are the implementer. Follow AGENTS.md exactly (its hard rules override anything else).",
        f"Execute the task in {rel}. This is round {rnd} of at most {MAX_ROUNDS}.",
    ]
    if rnd > 1:
        review = WORK / "reviews" / f"{task_id}.r{rnd - 1}.md"
        if not review.exists():
            sys.exit(f"round {rnd} needs the lead's review at {review.relative_to(ROOT)}")
        lines.append(f"The lead reviewed round {rnd - 1}: read {review.relative_to(ROOT).as_posix()} and resolve every "
                     f"numbered finding. Change nothing else.")
    lines.append(f"Finish by writing agent_work/reports/{task_id}.r{rnd}.md in the report format from AGENTS.md.")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task_id")
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"Codex model (default {DEFAULT_MODEL})")
    ap.add_argument("--network", action="store_true", help="allow network inside the sandbox (task must permit it)")
    ap.add_argument("--timeout", type=int, default=3600, help="seconds (default 3600)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if not 1 <= a.round <= MAX_ROUNDS:
        sys.exit(f"round must be 1..{MAX_ROUNDS}; past that, escalate to the owner")
    task = find_task(a.task_id)
    prompt = build_prompt(a.task_id, task, a.round)

    codex = shutil.which("codex")
    if not codex:
        sys.exit("codex CLI not found on PATH")
    runs = WORK / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    (WORK / "reports").mkdir(exist_ok=True)
    stem = f"{a.task_id}.r{a.round}"
    cmd = [codex, "exec", "-C", str(ROOT), "-s", "workspace-write", "--json",
           "-o", str(runs / f"{stem}.last.md")]
    if a.network:
        cmd += ["-c", "sandbox_workspace_write.network_access=true"]
    if a.model:
        cmd += ["-m", a.model]
    cmd.append("-")  # prompt from stdin: no shell-quoting issues on Windows

    if a.dry_run:
        print(prompt, "\n\n", " ".join(cmd))
        return 0

    print(f"[run_codex] {stem}: {task.name} -> codex exec (timeout {a.timeout}s)", flush=True)
    t0 = time.time()
    with open(runs / f"{stem}.jsonl", "w", encoding="utf-8") as log:
        try:
            proc = subprocess.run(cmd, input=prompt, text=True, encoding="utf-8", stdout=log,
                                  stderr=subprocess.STDOUT, timeout=a.timeout, cwd=ROOT)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            code = 124
    report = WORK / "reports" / f"{stem}.md"
    print(f"[run_codex] exit={code} in {time.time() - t0:.0f}s; "
          f"report={'present' if report.exists() else 'MISSING'} ({report.relative_to(ROOT).as_posix()}); "
          f"log=agent_work/runs/{stem}.jsonl", flush=True)
    return 0 if code == 0 and report.exists() else 1


if __name__ == "__main__":
    raise SystemExit(main())
