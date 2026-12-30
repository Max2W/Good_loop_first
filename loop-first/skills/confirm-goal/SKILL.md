---
name: confirm-goal
description: Before a long, vague or multi-step task, restate the goal and a checkable finish line in your own words, swap fuzzy wording for the field's exact term, then work through to that line without stopping for reversible choices. Use when a request could be read two ways or will run unattended.
---

# Confirm the goal, then don't stop

A misread goal costs seconds to fix before the work and a rewrite after it. Skip this for
one-line edits and questions you can answer directly.

## 1. Say it back

Read the relevant files first. Then, before editing anything, write at most five lines:

- **Goal:** the problem the person is trying to solve, in your words, not theirs.
- **Done when:** a check a script or a screen can answer yes or no to. "`make quick` passes
  and all 8 known fusions are found", not "the caller is improved".
- **Won't touch:** the nearest thing they might fear you'll change. Someone who asks to
  "hide duplicate photos" doesn't want them deleted.
- **Assuming:** any reading you picked where another was possible.

**Then keep going.** This is a note the person can correct, not a request for permission.
Stop and ask only if the possible readings lead to different work *and* a wrong guess can't
be undone, or would waste a large compute job. Ask one question, with your recommended answer.
If they said to wait for their confirmation, wait.

## 2. Find the exact word

If the request describes a feeling or a symptom ("make the jump smoother", "the clusters
look mushy"), find what practitioners call it before choosing a fix. The exact term usually
names the fix:

| They say | It could be | How to tell |
|---|---|---|
| "the jump feels stiff" | coyote time, input buffering | presses just after a ledge, or just before landing, are ignored |
| "the page feels slow when I click" | optimistic UI, or real latency | the server replies fast but the screen waits for it |
| "my samples cluster by day" | batch effect, or confounding | condition and day are mixed, or perfectly aligned |

List two or three candidates with the sign that separates them, look for that sign, and use
the winning term in the goal. Give a source for any term the person may not know, and only
one you opened. When they ask to learn the vocabulary, give 8 to 12 terms, most useful first.

## 3. Work to the finish line

- Take the smallest step the evidence supports, check it against "done when", keep it if it
  helped and revert it if it didn't.
- Decide reversible things yourself and record each choice. Fix small blockers on the way.
- Still ask before anything that can't be undone: deleting data, force-pushing, deploying,
  messaging people, or starting a costly job. This skill grants no new permissions.
- Don't loosen the finish line to reach it. If three different approaches fail, stop and
  report what you tried and what would unblock it.
- For runs over about an hour, keep a `decisions.tsv` outside git with time, decision, why,
  evidence and result, so the person can review it in a minute.

## 4. Report once

Lead with whether the finish line was met and the evidence (`verify-before-done` says what
counts). Then list the choices you made for them and anything that still needs them.
