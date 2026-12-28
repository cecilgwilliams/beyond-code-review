# Beyond Code Review

Skills for verifying AI-generated changes through behavior instead of by reading the diff, from the talk *Beyond Code Review: Verifying AI-Generated Changes Through Behavior*.

## Install (Claude Code)

In a Claude Code session:

```
/plugin marketplace add cecilgwilliams/beyond-code-review
/plugin install beyond-code-review@cecilgwilliams
```

Then restart Claude Code, or run `/reload-plugins`.

### Pin to a reviewed version

To install exactly v1.0.0 and keep updates from changing it, add the marketplace pinned to that release's commit (needs Claude Code v2.1.324 or later):

```
/plugin marketplace add cecilgwilliams/beyond-code-review@9f5ea84b5b8c2a6e6bf14f8a81f3f67fd2df2901
/plugin install beyond-code-review@cecilgwilliams
```

Read the files at that commit on GitHub before you install. Skills are instructions Claude follows, so review them as you would any code you run.

## The three skills

Use them in order, one step at a time. Each one stops and hands the decision to you.

| Step | Skill | What it does | What you decide |
|---|---|---|---|
| 1 | `/beyond-code-review:characterize-code` | Pins down what the code does today with approval tests, then measures complexity, branch coverage and mutation | Whether the evidence is good enough to approve |
| 2 | `/beyond-code-review:specify-change` | Turns the change into an example map and Gherkin scenarios, locks the tests, and writes the prompt for the agent | The answers to the business questions |
| 3 | `/beyond-code-review:verify-change` | After the agent's change, runs everything again, with the spec included in mutation testing | Whether to accept the change |

You can also just describe the task ("I need to change the discount rules in checkout safely") and Claude will pick the right skill.

## Ground rules

- The agent never approves a test, never answers a business question, and its own report is never evidence.
- The agent that makes the change works in a fresh session, without these skills, and can't edit the tests or the spec.
- Run tests in a container. Don't give it your credentials.

## Languages

The process works in any language. The skills include a tools table for Python, JavaScript/TypeScript, Java/Kotlin, C#/VB.NET, C/C++, PHP, Ruby and Go. Step-by-step references and the evidence script are for Python.

## Try it on a kata

The Gilded Rose kata is a good first run: characterize `update_quality`, then specify and verify adding "Conjured" items.

## License

MIT. See [LICENSE](LICENSE).
