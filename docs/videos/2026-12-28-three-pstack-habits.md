# Three habits from Lauren Tan's pstack

Notes on [三招讓AI 提速 60%，降本40%！](https://www.youtube.com/watch?v=97VIVNElT_w) by Rayz調查中
(28 Dec 2026, 9 minutes, Cantonese), and what this repo did with it. Studied 29–30 Dec 2026 from the
full published transcript (interview clips without captions are missing from it), then checked against the source of [pstack](https://github.com/cursor/plugins/tree/main/pstack)
(MIT, Lauren Tan) at commit `af458a9`. These are paraphrased notes, not a transcript.

## What the video teaches

| When | Habit | In practice |
|---|---|---|
| 1:06 | **Have the goal said back first** (`in-your-own-words`) | Give all the background, even a ten-minute voice note. Before it edits anything, the agent says what it thinks you want. You spot a misreading in seconds. |
| 1:40 | **Use the exact term** (`reframe`) | Prompts are limited by vocabulary. "Make the jump smoother" gets random gravity changes; "add coyote time" gets the right feature. If you lack the word, ask for 8 to 12 candidates with sources. |
| 2:57 | **Turn rules into checks** (`no-prose`) | Rule files grow with every correction, and nothing fails when a line is skipped. Delete what repeats the code, turn hard rules into checks whose error names the fix, and never keep both. |
| 4:41 | **Test the rules that are left** | Three arms (everything, only what's relevant, bare) with three runs each. Look for files nobody opened, grade blind, and apply a threshold set in advance: the full set must win by at least 2 points. |
| 5:48 | **Start small** | `no-prose` runs only when you ask. Point it at one folder first. |
| 6:19 | **Ask for real proof** (`prove empirically`) | Tests can be green while the favourites list is empty. The agent should open the app, click the button and show evidence. |
| 7:19 | **Give the agent a map** (`create-verification-skill`) | A list of features, how a user reaches each one, and what proves it works, kept up to date. |
| 8:12 | **Keep the thinking yourself** | Tan has agents write code but writes her own prose, because writing is how she thinks. |

## Do the numbers hold up?

The headline is "60% faster, 40% cheaper". Treat it as two people's anecdotes, not a forecast.

| Claim or study | What it says | How far to trust it |
|---|---|---|
| Lawrence, in the video | About 40% fewer tokens; median task time 317.9 s to 194.5 s | One developer's own project. That is 39% less time, or 1.63 times the speed, which is where "60% faster" comes from. |
| Kin, in the video | 43% fewer tokens, 30% faster | One developer's own project. Original data not found. |
| [Flavio Copes](https://flaviocopes.com/prune-agents-md/) | Median score 97 with full docs, 89 with a short summary, 96 with almost nothing; full docs used about 46.5% more input tokens | 18 runs, one repo. A summary that agents trusted over the code did worst. |
| [redreamality](https://redreamality.com/blog/pstack-0-15-51-no-prose-hands-on/) | `no-prose` built the checks well: 6 of 7 runs caught all 4 planted violations | 14 runs on a tiny repo. No run finished the comparison step, and one made unrelated changes. |
| [Khatri 2026](https://www.alphaxiv.org/abs/2607.27250) | No detectable difference from context files | 288 runs, but it could only have detected gaps over 30 points. |
| [arXiv 2601.20404](https://arxiv.org/abs/2601.20404) | **The opposite:** having an AGENTS.md went with 28.6% less run time and 16.6% fewer output tokens | 124 pull requests in 10 repos. |

**Conclusion:** turning a rule into a check is well supported. "Shorter is always better" is not.
So the skills here say to measure on your own tasks before deleting anything that needs judgment.

The video's figures about Tan's own work (3,127 merged changes in October, code comments cut from
65,824 to 1,227, required checks raised from 7 to 167) were not verified.

## What changed in the plugin (0.2.0)

| Habit | Where it went |
|---|---|
| Say the goal back, exact term | New skill `confirm-goal` |
| Real proof, feature map | `verify-before-done`, plus `references/verification-map.md` |
| Rules into checks, start small | `push-checks-up`, new section on slimming a rule file |
| Three arms, blind grading, threshold | `skill-eval`, new `ablation.py`, `ab_run.sh --overlay` |
| Run only when asked | `skill-eval` is now manual, so its description no longer costs tokens |

Two deliberate differences from the video:

- **It doesn't wait for you by default.** The video has the agent stop after restating the goal. The aim here
  is less hands-on time, so the agent writes the restatement and carries on, stopping only when a
  wrong guess would be costly or permanent. Say "wait for my OK" to get the video's version. The
  idea of continuing through reversible choices comes from pstack's own autonomy rules, not the video.
- **Safety rules are never pruned** until a working check has replaced them.

## Not adopted

- Installing pstack itself. It has about 60 skills, assumes Cursor-style pull request workflows, and its own docs
  say it spends extra tokens on subagents and review panels.
- A daily job to refresh the feature map. There is no app here to map yet.

## Not yet measured

The new instructions have not been tested on real agent runs. The scripts have tests, but whether
`confirm-goal` saves time is still a hypothesis. `skill-eval` is the way to find out.
