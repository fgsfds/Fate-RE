# Restoration agents

| Profile | Model and reasoning | Use |
| --- | --- | --- |
| [fate-research](../.codex/agents/fate-research.toml) | GPT-6.2 Sol, high | One unresolved compiler/ABI hypothesis |
| [fate-review](../.codex/agents/fate-review.toml) | GPT-6.2 Sol, medium | Independent C/ABI or verifier review |

Delegate independent judgment or useful overlap. Run ready probes, deterministic
checks, triage, CI observation and small docs edits directly.

## Assignment and ownership

Use `fork_turns="none"` and the profile's model/reasoning. Supply one question,
absolute cwd/runtime, frozen inputs, owned scratch, variant budget, outputs and
stop rule; keep the packet within 150 words plus paths. Reviewers use read-only
file APIs or bounded excerpts, not shell. Give raw evidence without an intended verdict.

The integrator owns shared edits, acceptance and publication under the user's
instructions. Researchers edit only assigned scratch. Use one windowless DOSBox
lease for this checkout; freeze inputs during gates. Stop at the first useful
result and verify that required artifacts exist. On pause, stop launches and
observe any live compiler until exit, or return its live handle.

Keep [exact gates](../.agents/skills/fate-exact-restoration/SKILL.md), complete context
guards, LE typing and honest attribution. Compare identical frozen inputs and
cache conditions when measuring workflow changes. Separate saved-candidate
requalification from fresh research and include parent corrections;
model prices or instruction length do not establish measured token savings.

## CI observation

Use connected GitHub GET requests, paginate and filter the exact SHA/event:

- `/repos/{owner}/{repo}/actions/runs?head_sha={sha}&event=push&per_page=100&page={page}`
- `/repos/{owner}/{repo}/actions/runs/{run}/attempts/{attempt}/jobs?per_page=100&page={page}`

If a filtered list is unexpectedly empty, paginate unfiltered runs and compare
`head_sha`. Check commit checks/statuses too. The workflow is currently
`Build and verify Fate` / `build`; a PR-only wrapper does not verify a push.
Retain live handles and poll at 30â€“60-second intervals with real clock deadlines.
Timeouts do not terminate jobs or authorize retries/cancellation/comments.

Pending, absent or skipped required checks are unverified. An aggregate pending
status with zero contexts is not itself a pending check. Report extra failures
and establish their required/optional policy before claiming overall success.

A paused broader goal stays paused during bounded configuration or docs work.
