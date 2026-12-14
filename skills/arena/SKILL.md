---
name: arena
description: "Spawn N parallel candidates at the same task, pick a base, graft the strongest parts of the losers into it. Use for /arena, 'arena this', 'throw it in the arena', or when one attempt at a non-trivial artifact would lock in the wrong shape."
disable-model-invocation: true
---

# Arena

Open a todolist with one entry per phase (Frame, Fan out, Cross-judge, Pick, Graft, Verify) before launching anything.

## Phase A: Frame

Every candidate gets the same prompt, so the prompt is the contract.

1. State the artifact each candidate is producing.
2. Derive the rubric: 3-6 concrete gradeable criteria for what success looks like on *this* task. It is the picker's tool in Phase D. Candidates only see the task.
3. Pick the seats. The Agent tool accepts `model: sonnet | opus | haiku`; give each seat what the tool takes and name the runner for each seat. When the same model fills several seats, separate them by design direction instead of by model — the smallest correct shape, the most robust to failure, the easiest to extend. Never run fewer than two seats, and say which direction each name stands for.
4. Give each candidate its own output location — a git worktree where possible, otherwise `/tmp/arena-<slug>/candidate-<n>/`. Two candidates never write the same file.

## Phase B: Fan out

Spawn all seats in one message with the Agent tool, each with the task, the path to the shared grounding, its own output path, and instructions to produce the artifact plus a short rationale naming the alternatives it considered and what it rejected. Use background agents when the tool offers it.

If a candidate produces no output, proceed with N-1 and note the dropout.

## Phase C: Cross-judge

After all Phase B candidates complete, spawn one read-only judge subagent (`subagent_type: Explore`) with the rubric and the candidate paths. It scores each candidate by path label, criterion by criterion, and recommends a base, while you read in Phase D. If the judge is the same model as the parent, say that the cross-vendor check did not run.

## Phase D: Pick a base

Read every candidate end to end before picking. Score each against the rubric criterion by criterion, not on holistic feel, and compare with the judge when Phase C ran one. Agreement on the base confirms the pick. Disagreement means one of you is biased or the rubric was ambiguous — read both rationales before deciding.

Pick the base a future maintainer can extend most easily without breaking invariants. When two feel tied, prefer the cleaner boundary or the smaller API.

## Phase E: Graft

Walk each losing candidate once more for what is worth porting into the base — usually one or two things per candidate, not most of it. Fold each graft in by hand so the result stays coherent under one mental model. Don't paste mechanically. Design each graft as if the requirement had been there from the start, not as a patch on the winner.

If the candidates converge on one shape, that is strong agreement: note it and ship the consensus shape, no graft needed. If they wildly diverge, Phase A was under-specified — reframe and re-run rather than averaging the divergence.

## Phase F: Verify

Verify the synthesized artifact like any other output, per the `verification-before-completion` skill: run it, read the real values, look at the diff. If verification finds a problem the arena missed, either Phase A was wrong (re-frame and re-run) or a candidate caught it and you missed the graft (go back to Phase E). Don't paper over it.

## Outputs

One synthesized artifact, with a short synthesis note naming the base and why, the judge's verdict or that Phase C skipped it, each graft with its source candidate, what was rejected and why, any convergence or dropouts, and the verification result.
