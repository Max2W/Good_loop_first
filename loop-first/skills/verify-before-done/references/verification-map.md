# Verification map

A verification map tells an agent that has never seen the app how to start it, reach each
feature and recognise that it works. Write it once per project, as a project skill at
`.claude/skills/verify-<app>/SKILL.md`, so it loads only when needed.

Get the answers from the repo (README, Makefile, package scripts, existing end-to-end tests).
Ask the person only for what isn't there, such as a test login.

## Template

```markdown
---
name: verify-<app>
description: Start <app>, use its features as a user would, and capture evidence. Use after changing <app>.
---

## Start
Command, how to tell it is ready to use, and the seed data it needs.

## Healthy?
One read-only check that this is the right build and it is responding.

## Features
| Feature | How a user gets there | What to do | What proves it worked |
|---|---|---|---|
| Save a photo | Gallery > photo > heart icon | Click, then reload | Photo is listed under Favourites |

## Evidence
Where screenshots and logs go. Clean-up must not delete them.

## Stop
Stop only what you started, by process id. Remove scratch data.
```

## Rules

- Start with the three to five features people use most.
- Prefer stable handles (labels, routes, prompt text) to screen coordinates.
- Use test accounts and synthetic data. Never write a password or key into the map.
- Follow the map from start to stop once before relying on it. An unrun map is a draft.
- When a step no longer matches, decide which is wrong. If the app moved, fix the map. If the
  app broke, report the bug and leave the map alone.
