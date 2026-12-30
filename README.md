# Beyond Code Review

**Make the right change. Break nothing else.**

A set of skills that let you verify an AI agent's change through behavior instead of by reading every line of the diff. From the talk *Beyond Code Review: Verifying AI-Generated Changes Through Behavior*.

AI agents can change a lot of code quickly. Reviewing those changes line by line is slow, and it checks the wrong thing: a diff shows what the code says, not what it does. The changes that hurt are the ones that look reasonable: a boundary off by one, a rule applied to one case more than intended, behavior nobody asked for. In legacy code, the existing tests often protect less than they seem to. In one run, the sample tests covered 100% of the lines and protected nothing, because they already failed.

So instead of judging the code, you judge its behavior, with three questions:

1. **What does it do today?** Before anything changes, record the current behavior in tests: every effect, on both sides of every boundary. After the change, any difference shows up as a diff you can read, so a surprise can't hide.
2. **What should change?** Decide the change with the business, as concrete examples, before any code is written. Anything the examples don't settle becomes a question for a person, not a guess by the agent.
3. **Would the tests notice if it were wrong?** Break the code on purpose, many times, and count how often the tests catch it. Each break that slips through is a gap in the tests or a decision nobody made.

![The flow: four tabs, seven steps, and where you decide](docs/flow.svg)

An agent is good at the legwork: finding the boundaries, writing hundreds of cases, running the breaks. It's bad at knowing what the business wants, and it shouldn't grade its own work. So the skills split the job. Three separate agent sessions do the legwork, the one that makes the change never sees how it will be judged, and every decision stays with you: approving today's behavior, answering the business questions, accepting the change.

**What you get:** a change you can accept on evidence rather than a skim of the diff. Approved tests pin today's behavior, executable examples say what changed and why, mutation scores show how well the tests catch mistakes before and after, and a record shows every decision and who made it.

**Where it helps most:** changing code with few or weak tests, especially when an agent makes the change.

## The ideas behind it

**Characterization testing** (steps 0–1). Michael Feathers coined the term in *[Working Effectively with Legacy Code](https://www.oreilly.com/library/view/-/0131177052)*: a test that records what the code does today, not what it should do, so you can change the code and see exactly what moved. I've used the technique for years, starting with software at a nuclear power plant; [Characterization Testing in Nuclear Power and Software](https://www.industriallogic.com/blog/characterization-testing-in-nuclear-power-and-software/) tells that story and walks through the Gilded Rose kata. The skills write these as combination approval tests with [ApprovalTests](https://approvaltests.com), which turns "is this right?" into "read this file and approve it."

**Specification by Example** (steps 2–3). Gojko Adzic's *[Specification by Example](https://www.manning.com/books/specification-by-example)* describes how teams agree on a change through concrete examples that become executable tests. The book draws on case studies of real teams; I was the technical lead of one of them, Iowa Student Loan (Chapter 14). The skills use Matt Wynne's [Example Mapping](https://cucumber.io/blog/bdd/example-mapping-introduction/) to find the rules and the open questions, then write the examples in Gherkin.

**Mutation testing** (steps 1 and 5) checks the tests themselves: it makes small changes to the code and counts how many your tests catch. Richard Lipton came up with the idea; DeMillo, Lipton and Sayward's *[Hints on Test Data Selection](https://doi.org/10.1109/C-M.1978.218136)* (1978) introduced it. A surviving mutant is either a gap in the tests or a decision nobody made.

**How it fits together.** BDD and ATDD are both forms of Specification by Example, and they cover the specification steps. Characterization comes before them, and Verify takes the place of TDD. TDD checks the code from the inside while a developer writes it. When an agent writes the code and you can't watch, Verify checks it from the outside. Here is where the steps sit in a team's usual story workflow:

![Beyond Code Review: the people's loop around the agent's loop](docs/loop.svg)

## Install

### Claude Code

In a Claude Code session:

```
/plugin marketplace add cecilgwilliams/beyond-code-review
/plugin install beyond-code-review@cecilgwilliams
```

Then restart Claude Code, or run `/reload-plugins`.

#### Pin to a reviewed version

To install exactly v1.0.5 and keep updates from changing it, add the marketplace pinned to that release's commit (needs Claude Code v2.1.324 or later):

```
/plugin marketplace add cecilgwilliams/beyond-code-review@ebef9c4fa1d08d3302ab4a8ad4f500f7d2d84d5d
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

In the three agent tabs (not Shell), start Claude from your code folder, where the tests run. The lock only applies when Claude starts there:

```
cd <your code folder>
claude
```

The Shell tab stays a plain shell.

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

In the Shell tab, check what changed before every commit, and check what's staged (`git status --short`) between `git add` and `git commit`: one commit per step, one branch per run.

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
