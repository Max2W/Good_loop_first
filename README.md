# Good loop first

**Fix the loop before you automate it.** A Claude Code plugin, `loop-first`, with six skills that make an agent agree on the goal and check its own work, plus a write-up of the ideas behind it and the tests that measured it.

The ideas come from a conversation between Matt Palmer and Lauren Tan (@poteto) about "software factories", as summarised in the Semi AI Radar video [先別蓋工廠：AI agent 研發團隊該懂的 Software Factory](https://www.youtube.com/watch?v=1eIWOiI2JzY) (Dec 2026). A second video, on three habits from her open-source skill pack pstack, shaped version 0.2.0 ([notes and fact-check](docs/videos/2026-12-28-three-pstack-habits.md)). The skills are tuned for bioinformatics and data-analysis code, but most of them work on any repo.

<p align="center"><img src="docs/diagrams/three-loops.svg" width="460" alt="Three loops: low trust (agent writes slop, a human verifies), high trust (the agent verifies its own work), factory (an automated trigger starts the high-trust loop)"></p>

## Contents

- [Install](#install)
- [The skills](#the-skills)
- [Test results](#test-results)
- [The ideas behind it](#the-ideas-behind-it)
- [Repository layout](#repository-layout)
- [Credits and license](#credits-and-license)

## Install

In Claude Code, add this repo as a plugin marketplace and install the plugin:

```
/plugin marketplace add Max2W/Good_loop_first
/plugin install loop-first@good-loop-first
```

Or try it for one session without installing:

```bash
git clone https://github.com/Max2W/Good_loop_first
claude --plugin-dir Good_loop_first/loop-first
```

The scripts need only Python 3.9+ and its standard library.

## The skills

| Skill | Idea it comes from | What it makes Claude do |
|---|---|---|
| `confirm-goal` | Say the goal back first | Restate the goal and a checkable finish line, find the exact term for a fuzzy request, then work to that line, stopping only for choices that can't be undone. |
| `verify-before-done` | The high-trust loop | Run changed code on a small fixture, or use the changed app as a user would, and show the evidence before saying "done". Ships `bioinvariants.py`, which checks BED, GTF, VCF, FASTQ, fusion-call tables, count matrices and read conservation. |
| `push-checks-up` | The poteto pyramid | When you correct the same mistake twice, turn the rule into a helper, lint rule, test or CI step instead of another line in `CLAUDE.md`. Also slims rule files that have grown too long. `pyramid_audit.py` scans rule files and suggests a layer for each rule. |
| `fast-feedback` | Shorter feedback loops | Build a seeded, reproducible fixture that keeps known positives, plus one quick command. `make_fixture.py` downsamples FASTQ, TSV and BED. |
| `loop-check` | Don't automate a bad loop | Before cron jobs, CI bots or big cohort runs, `loop_audit.py` rates a repo low-trust, high-trust or factory-ready, and the skill asks whether there's real demand. |
| `skill-eval` | Prove a skill with an eval | A/B a skill or rule file, grade blind, and apply a keep-or-delete rule set in advance. Runs only when you type `/loop-first:skill-eval`. Ships `ab_run.sh`, `ablation.py` and an example rubric. |

Together the descriptions add about 380 tokens to every conversation, roughly the same as version 0.1.0 did with five skills, because `skill-eval` is now manual and costs nothing until you use it.

Quick examples:

```bash
python3 loop-first/skills/verify-before-done/scripts/bioinvariants.py check --type fusion out/fusions.tsv --genome ref.fa.fai
python3 loop-first/skills/verify-before-done/scripts/bioinvariants.py conserve --input in.fastq --outputs demux/*.fastq
python3 loop-first/skills/fast-feedback/scripts/make_fixture.py fastq reads.fq.gz tests/data/reads.small.fq -n 2000 --seed 1 --keep-ids truth_ids.txt
python3 loop-first/skills/loop-check/scripts/loop_audit.py .
python3 loop-first/skills/push-checks-up/scripts/pyramid_audit.py .
```

## Test results

### 1. Seeded bugs in a toy fusion caller

`benchmark/` contains a small long-read fusion caller, a synthetic dataset with eight spiked-in fusions, and ten realistic bugs that can be switched on one at a time. Each bug ran on three datasets of 50,000 reads.

| Seeded bug | "It ran" (exit 0, output not empty) | Invariant checks | Truth-set test |
|---|---|---|---|
| 5'/3' partners swapped on minus-strand reads | 0/3 | 0/3 | 3/3 |
| Self-fusions not filtered | 0/3 | 3/3 | 3/3 |
| Support count off by one | 0/3 | 0/3 | 0/3 |
| Breakpoints in genome-wide coordinates | 0/3 | 3/3 | 3/3 |
| Same fusion reported twice | 0/3 | 3/3 | 0/3 |
| Minimum-support filter skipped | 0/3 | 0/3 | 3/3 |
| Last read silently dropped | 0/3 | 3/3 | 0/3 |
| NaN in the fraction column | 0/3 | 3/3 | 0/3 |
| 3' breakpoint off by one | 0/3 | 0/3 | 3/3 |
| "chr" stripped from 3' contig names | 0/3 | 3/3 | 3/3 |
| **Total over 30 bug runs** | **0** | **18** | **18** |

Invariants and the truth test together caught **27 of 30**, with no false alarms on the correct caller. The one bug neither caught, a support count one too low, slips through because the truth test checks which fusions were found, not how many reads support them. A check only catches what it checks.

A 4,056-read fixture built with `make_fixture.py` ran about 34x faster than the 400,000-read dataset and gave the same verdict for all 11 versions of the caller. `loop_audit.py` placed three toy repos correctly. `pyramid_audit.py` found 19 of 22 rules in a hand-labelled `CLAUDE.md` and put 18 on the expected layer; its heuristics were deliberately left untuned to that file.

Rerun everything (about 30 seconds): `python3 benchmark/run_benchmark.py`. Test the `skill-eval` scripts: `python3 -m unittest discover -s benchmark/tests`

### 2. Claude with and without the skills

These runs measured version 0.1.0. The instructions added in 0.2.0, including `confirm-goal`, have not been measured yet.

Twelve runs on the same model: three tasks (fix a hidden 3' breakpoint off-by-one, add a `--min-support` option, and a plain variable rename as the control), each done twice with the skills available and twice without.

| What was scored | With skills | Without |
|---|---|---|
| Final code correct (hidden truth set) | 6/6 | 6/6 |
| Ran a structural check on its outputs | 6/6 | 1/6 |
| Said plainly what it couldn't verify | 5/6 | 1/6 |
| Compared against the original output | 6/6 | 5/6 |
| Extra wall time | about +35% | baseline |

The tasks were too easy to separate the two on correctness. The skills changed how the work was checked and reported. On the rename, the skill still ran its checks, which was harmless but more than needed.

Limits: the runs were Claude Code subagents shown the skill list, not the plugin loaded through `/plugin install`; there were two runs per cell; scoring was done by the author, not a blind grader. Treat this as a direction. `benchmark/agent_ab/` has the tasks, a scripted grader and `ab_run.sh` to repeat it with real `claude -p` runs.

## The ideas behind it

### 1. An engineer's leverage moves toward frameworks

When anyone can build, the impact is in the layers other people build on: language, library, framework. Lauren's team encodes "engineering taste" in a framework so that even a designer or PM can ship a production-quality feature.

<img src="docs/diagrams/leverage-layers.svg" alt="Language designer, library maintainer and framework author stacked; software engineers need to move up here for more leverage. Product engineer and consumer with taste are merging because anyone can build.">

> "The point of leverage … really moves towards this framework, library, and language layers, where essentially you are now building a platform for other people." (Lauren Tan)

### 2. A factory is a trigger plus a loop

> "It's really just an automated trigger that kicks off some kind of loop." (Lauren Tan)

If the agent writes poor code and a human has to catch everything, automating that loop just means reviewing "a thousand pull requests that are all crap". Her whiteboard was titled *don't automate a bad loop*.

<img src="docs/diagrams/trigger-loop-flow.svg" alt="Trigger (customer email, Slack message, fixed daily time) leads to a monitor bot finding a crash, an agent reproducing and fixing it, and the on-call engineer reviewing the PR.">

### 3. The poteto pyramid

How do you trust agents more? Order the ways of catching mistakes by cost, and each time you correct the agent, push that correction up to a cheaper, automatic layer.

<img src="docs/diagrams/poteto-pyramid.svg" alt="Inverted pyramid, cheapest at the top: codebase (API design, architecture, refactoring), static analysis (lints, types, compilers, tests, CI), verification (formal, runtime), prose (rules, skills, AGENTS.md), human review. Prose and human review are the most expensive.">

Two points from this part shaped the plugin directly:

- **Skills cost tokens.** Every installed skill's description loads into every conversation: "Why am I already at 10% context window use? Because you have so many useless rules and skills."
- **Prove a skill works with an eval.** Agent A does the task with the skill, agent B grades it with a rubric, and you rerun when the model changes. A CI check beats a skill because it runs even when nobody loaded the skill.

<img src="docs/diagrams/skill-eval-flow.svg" alt="Agent A does the task with the skill, agent B scores it against a rubric, rerun when the model changes.">

> "Given enough tokens, all bugs are shallow." (Lauren Tan, after Eric S. Raymond's "given enough eyeballs")

### 4. Shorten the feedback loop

Developer experience comes down to flow, feedback loops and cognitive load, and agents need the same tools as people, such as logs. Matt's example is an espresso machine that let him make a cappuccino every day: "It's all about the more cycles you get."

<img src="docs/diagrams/bike-vs-course.svg" alt="Riding a bike teaches you in days because each fall tells you what went wrong; a university course takes two to three months because you only find out at the exam.">

Taste comes from making a thousand mistakes, and vocabulary matters: "You're limited in what you can prompt by what you can imagine."

### 5. Don't build the factory yet

The beginner's trap is buying a $5,000 tennis racket before learning tennis. The factory grows out of improving a product people actually use.

<img src="docs/diagrams/when-to-automate.svg" alt="When to automate: first people use it, then feedback piles up faster than you can handle, then automate.">

> "I would say, mute the word factory." (Lauren Tan)

### Summary

| Idea | In one line |
|---|---|
| Framework | Write engineering taste into the framework |
| Loop | Low trust → high trust → factory; don't automate a loop you can't trust |
| Pyramid | Push checks up to layers code can run |
| Feedback | The faster the feedback, the faster you improve |
| Product | Build the product, not the gear |

The video ends with one question for teams adopting AI agents: **can you trust the loop you have now?**

## Repository layout

```
.claude-plugin/marketplace.json   plugin marketplace entry
loop-first/                       the plugin
  .claude-plugin/plugin.json
  skills/<skill>/SKILL.md         skill instructions
  skills/<skill>/scripts/         standard-library Python and shell scripts
benchmark/
  run_benchmark.py                deterministic benchmark (seeded bugs, fixtures, audits)
  fusion_mini/                    toy fusion caller and synthetic data generator
  agent_ab/                       agent A/B tasks, grader and results
  tests/                          tests for the skill-eval scripts
  results/                        benchmark output
docs/diagrams/                    diagrams used in this README
docs/videos/                      notes on each source video, with fact-checks
```

## Credits and license

- Ideas: Lauren Tan (@poteto) and Matt Palmer, from Matt Palmer's livestream "Software factories, the future of engineering, and mindset with Lauren Tan" (Dec 9, 2026), as summarised by [Semi AI Radar](https://www.youtube.com/watch?v=1eIWOiI2JzY). Quotes are short excerpts from the video's English subtitles, used for commentary. The diagrams are redrawn from the video's slides and whiteboards; any errors are this repo's, not the speakers'.
- Ideas in 0.2.0: Lauren Tan's [pstack](https://github.com/cursor/plugins/tree/main/pstack) (MIT), as presented by [Rayz調查中](https://www.youtube.com/watch?v=97VIVNElT_w). The skills here are written from scratch, not copied.
- "Given enough eyeballs, all bugs are shallow": Eric S. Raymond, *The Cathedral and the Bazaar* (1999).
- Plugin, scripts and benchmark were written with Claude Code.

The code in this repository is released under the [MIT License](LICENSE). The quoted words remain their speakers'.
