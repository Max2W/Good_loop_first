# Good loop first

**Fix the loop before you automate it.** A Claude Code plugin, `loop-first`, with five skills that make an agent check its own work, plus a write-up of the ideas behind it and the tests that measured it.

The ideas come from a conversation between Matt Palmer and Lauren Tan (@poteto) about "software factories", as summarised in the Semi AI Radar video [先別蓋工廠：AI agent 研發團隊該懂的 Software Factory](https://www.youtube.com/watch?v=1eIWOiI2JzY) (Dec 2026). The skills are tuned for bioinformatics and data-analysis code, but most of them work on any repo.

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
| `verify-before-done` | The high-trust loop | Run changed code on a small fixture and check its outputs before saying "done". Ships `bioinvariants.py`, which checks BED, GTF, VCF, FASTQ, fusion-call tables, count matrices and read conservation. |
| `push-checks-up` | The poteto pyramid | When you correct the same mistake twice, turn the rule into a helper, lint rule, test or CI step instead of another line in `CLAUDE.md`. `pyramid_audit.py` scans rule files and suggests a layer for each rule. |
| `fast-feedback` | Shorter feedback loops | Build a seeded, reproducible fixture that keeps known positives, plus one quick command. `make_fixture.py` downsamples FASTQ, TSV and BED. |
| `loop-check` | Don't automate a bad loop | Before cron jobs, CI bots or big cohort runs, `loop_audit.py` rates a repo low-trust, high-trust or factory-ready, and the skill asks whether there's real demand. |
| `skill-eval` | Prove a skill with an eval | A/B a skill with and without it, grade with a rubric, rerun when the model changes. Ships `ab_run.sh` and an example rubric. |

Together the five descriptions add about 370 tokens to every conversation. That's why there are five skills and not twenty.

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

A 4,056-read fixture built with `make_fixture.py` ran about 37x faster than the 400,000-read dataset and gave the same verdict for all 11 versions of the caller. `loop_audit.py` placed three toy repos correctly. `pyramid_audit.py` found 19 of 22 rules in a hand-labelled `CLAUDE.md` and put 18 on the expected layer; its heuristics were deliberately left untuned to that file.

Rerun everything (about 30 seconds): `python3 benchmark/run_benchmark.py`

### 2. Claude with and without the skills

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
  results/                        benchmark output
docs/diagrams/                    diagrams used in this README
```

## Credits and license

- Ideas: Lauren Tan (@poteto) and Matt Palmer, from Matt Palmer's livestream "Software factories, the future of engineering, and mindset with Lauren Tan" (Dec 9, 2026), as summarised by [Semi AI Radar](https://www.youtube.com/watch?v=1eIWOiI2JzY). Quotes are short excerpts from the video's English subtitles, used for commentary. The diagrams are redrawn from the video's slides and whiteboards; any errors are this repo's, not the speakers'.
- "Given enough eyeballs, all bugs are shallow": Eric S. Raymond, *The Cathedral and the Bazaar* (1999).
- Plugin, scripts and benchmark were written with Claude Code.

The code in this repository is released under the [MIT License](LICENSE). The quoted words remain their speakers'.
