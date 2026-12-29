# Beyond Code Review

**Make the right change. Break nothing else.**

![The flow: four tabs, seven steps, and where you decide](docs/flow.svg)

Skills that let you verify an AI agent's change through behavior instead of by reading every line of the diff. From the talk *Beyond Code Review: Verifying AI-Generated Changes Through Behavior*.

You record what the code does today, decide with the business what must change, let a fresh agent make the change, then break it on purpose to see whether your tests notice. The agent does the legwork. You make every decision.

## Install

### Claude Code

In a Claude Code session:

```
/plugin marketplace add cecilgwilliams/beyond-code-review
/plugin install beyond-code-review@cecilgwilliams
```

Then restart Claude Code, or run `/reload-plugins`.

#### Pin to a reviewed version

To install exactly v1.0.4 and keep updates from changing it, add the marketplace pinned to that release's commit (needs Claude Code v2.1.324 or later):

```
/plugin marketplace add cecilgwilliams/beyond-code-review@8ce2e883ec2c2abd4ea566df3ed106567f8411b3
/plugin install beyond-code-review@cecilgwilliams
```

Read the files at that commit on GitHub before you install. Skills are instructions your agent follows, so review them as you would any code you run.

### Other agents

Codex, Copilot, Cursor and others read the same skill format. Copy the three folders in [`plugins/beyond-code-review/skills/`](plugins/beyond-code-review/skills/) into your agent's skills folder. Two things differ from Claude Code: you call the skills your agent's way, and you lock the tests with your agent's own setting for blocking edits (or read-only files and a CI check). Only Claude Code has been tested so far.

## Before you start

Open four terminal tabs and label them:

| Tab | What happens there |
|---|---|
| **Shell** | everything you run yourself: git, tests, approvals |
| **Characterize & specify** | an agent session, steps 0–3 |
| **Change** | an agent session with the plugin **off**, step 4 |
| **Verify** | an agent session, steps 5–6 |

Start every agent session from your code folder, where the tests run:

```
cd <your code folder>
claude
```

## Start

In your **Characterize & specify** tab, give the first skill one sentence about the change, a ticket ID, or a pointer to the requirements:

```
/beyond-code-review:characterize-code We're adding the "Conjured" items described in GildedRoseRequirements.md to update_quality.
```

From there, each skill stops whenever a decision is yours and ends with your next steps: numbered, one action each, with the command to run, what to expect, and which tab comes next.

## What happens

| Step | Where | What happens | You decide |
|---|---|---|---|
| 0–1 | Characterize & specify, then Shell | `characterize-code` checks for its tools, records today's behavior in approval tests, and measures complexity, coverage and mutation | whether to approve today's behavior |
| 2–3 | Characterize & specify, then Shell | `specify-change` asks the business questions, writes an example map and a feature file, locks them, writes the glue and confirms the new examples fail | the answers to the business questions |
| 4 | Change, then Shell | a fresh agent, with the plugin off, makes the change from the prompt `specify-change` gave you | |
| 5–6 | Verify, then Shell | `verify-change` traces every changed line to a rule, runs mutation testing with the examples included, and asks about anything nobody decided | each open question, then approval |

In the Shell tab, check what changed before every commit: one commit per step, one branch per run.

If a skill's next steps leave out something on this page, ask it for that step before you go on.

## Ground rules

- The agent never approves a test, never answers a business question, and its own report is never evidence. You rerun every command yourself.
- The agent that makes the change works in a fresh session without these skills, so it never sees how it will be judged, and it can't edit the tests or the spec.
- Run tests in an isolated environment. Never point them at production data, and don't give the agent your credentials.

## Languages

The process works in any language. The skills give commands for Python, JavaScript/TypeScript, Java/Kotlin, C#/VB.NET, C/C++, PHP, Ruby and Go. The step-by-step references and the evidence script are for Python.

## By hand

To do it without an agent, or to see what the skills do underneath, follow [the method](docs/method.md).

## Try it on a kata

The [Gilded Rose kata](https://github.com/emilybache/GildedRose-Refactoring-Kata) is a good first run: characterize `update_quality`, then specify and verify adding "Conjured" items.

## License

MIT. See [LICENSE](LICENSE).
