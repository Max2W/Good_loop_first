---
name: loop-check
description: Before automating agent work (cron jobs, CI bots, hooks, scheduled or batch agent runs, launching a large Snakemake/Nextflow job, "software factory" setups), audit whether the loop can verify itself and whether there is real demand. Use when the user asks to automate, schedule or scale up a task.
---

# Don't automate a bad loop

A software factory is "an automated trigger that kicks off some kind of loop". If the
loop needs a human to catch every mistake, automating it just produces "a thousand pull
requests that are all crap" and wasted tokens. Fix the loop first.

Unattended runs also need a finish line a script can check and a rule for when to stop. If
either is missing, use `confirm-goal` first.

## Steps

1. **Place the loop on the ladder.**

   ```bash
   python3 scripts/loop_audit.py /path/to/repo
   ```

   `scripts/` is the folder next to this SKILL.md. It reports one of:
   - **low-trust**: agent writes, a human verifies. Don't automate. Fix the loop.
   - **high-trust**: the agent can check its own work (tests on a small fixture,
     output invariants).
   - **factory-ready**: high-trust, plus CI and one quick command. Automation is safe
     on the technical side.

2. **Ask the question the script can't answer: is there demand?** Matt Palmer's order
   is: the product has users, then feedback piles up faster than you can handle it,
   then you automate. For research code: are the results used (a paper, a lab member,
   a collaborator), and are you re-running this by hand often enough to hurt? If not,
   say so and suggest running it manually for now. "Mute the word factory."

3. **Name the trigger and the loop explicitly** before building anything: what starts
   it (a cron time, a new sequencing run landing, a Slack message, an issue), what the
   agent does, how the agent verifies, and who reviews what reaches them.

4. **Recommend the smallest next step**: usually the top fix from the audit, not the
   automation itself. Large compute jobs count too: run the fixture first and the full
   cohort only once the fixture passes.

Don't create schedules, workflows, hooks or bots without the user's go-ahead. This
skill only audits and recommends.
