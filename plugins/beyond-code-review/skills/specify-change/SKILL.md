---
name: specify-change
description: Turn a change into business rules and examples the business has decided, before an AI agent writes the code. Drafts an example map (rules, sharp examples, open questions), gets the person's decisions, writes a Gherkin feature file and step code, locks the spec and tests against agent edits, confirms a red run, and hands over a prompt for the agent that makes the change. Use this whenever someone wants to specify a change by example, run example mapping, write a feature file or BDD scenarios for a change, turn a bug or quirk into rules, prepare a spec or prompt before letting an agent change code, or lock tests so an agent can't edit them. Step 2 of the Beyond Code Review process, after characterize-code.
---

# Specify a change

Decide what must change before anyone changes it, in examples the business agrees with. Agents are good at spotting the open questions in a change and bad at knowing the answers, because the answers are business decisions. This skill gets the questions asked and answered, turns the answers into executable examples, and locks them so the agent making the change can't move the goalposts.

This is step 2 of the Beyond Code Review process:
1. **characterize-code**: record today's behavior
2. **specify-change** (this skill): the business decides what must change; a feature file says so
3. *the change itself*, made by an agent from the prompt this skill hands over, without these skills, so it never sees how it will be judged
4. **verify-change**: check the change, break it on purpose, record

If the code isn't characterized yet, suggest characterize-code first. A spec says what must change; characterization says what must not.

## Ground rules

- **Never answer a business question.** Write each one down with the options you see, explain what each option would mean, and ask. Record the answer in the person's words.
- **Examples come from decisions, not from the code.** Today's behavior goes in the "today" column; the expected column comes from the business.
- **Step code acts as a user.** It drives the real entry points and reads what a user sees and what was saved. It never calls the code under change directly.
- **Your report is not evidence.** The person reruns the red run before committing.
- **The person runs the process.** If they change the order or scope of a step ("lock first, steps later"), follow it. If you disagree, say why and ask; never reorder on your own, even for a good reason.
- **Stop at every handoff.** A handoff ends your turn. Wait for the person to review and commit before starting the next step, even when the next step looks obvious.
- **The lock applies to you too.** Once the spec is locked, change it by writing a patch for the person to review and apply. Never edit a locked file with a shell command.

## 1. Draft the example map

Start from the change and from what characterization showed (quirks found there are often the reason for the change). Use the template in `references/templates.md`:
- **Story:** one sentence.
- **Rules:** one per behavior that must change or must hold.
- **Examples:** sharp, concrete and far from the limits, each with today's result and the expected result. Check each "today" value against the code or the characterization output.
- **Questions:** everything the rules leave open, with the options you see.
- **Out of scope:** what this change won't touch.

Good questions to look for:
- **Which of two existing behaviors is right?** In one run, the cart page and checkout computed prices differently.
- **Rounding, limits, order:** half-cents, "at or above," a code entered after the order is already $0.
- **Time:** what holds between showing something and acting on it, and for how long.
- **What counts:** which items are listed or counted, and whether failed attempts count.

## 2. Ask, and record the decisions

Ask the questions together, and keep a decisions table: question, the person's answer, the rule it became. For each answer, point out its consequences before moving on:
- "Cutting off cents everywhere changes the cart page too."
- "Using what the customer saw means storing it on the server, never trusting it from the form."

Turn each decision into a rule with at least one example.

Questions keep arriving after this step: from reviewing the agent's code, from the agent itself, and from mutation in verify-change. Each one goes into the same table with its source. The map and the feature file change first, then the code.

## 3. Write the feature file

Write Gherkin in business language from the map, with no code:
- a Background for shared setup, in plain words ("10% off, expired yesterday");
- a Scenario Outline with an Examples table per rule where rows share a shape;
- separate scenarios where the check differs (what was listed, what was counted, what happens after time passes);
- both sides of every limit (29 and 31 minutes), plus the case that could stretch it (a failed attempt in between).

**Handoff:** the person reads the map and the feature file and commits them.

## 4. Lock

Lock in two stages, so the spec is protected while the steps are written:
1. **Now:** the feature file, the characterization tests, the approved files, the evidence and the lock itself. Leave the step folder and the environment file unlocked, because step 5 writes them.
2. **After step 5:** add the step folder and the environment file.

Templates for both are in `references/templates.md`. Put the lock where the agent sessions will start: Claude Code reads `.claude/settings.json` from the folder the session starts in, so if the code lives in a subfolder and sessions start there, the lock goes there too. Tell the person which folder to start sessions from. A lock on file edits doesn't block shell commands, so `git status` after every step is the backstop.

**Handoff:** the person commits the lock.

## 5. Write the step code, and confirm the red run

Write the step definitions, or give a separate session the step 3 prompt in `references/templates.md`. The steps should:
- drive the app through its real entry points (an HTTP test client, a CLI, a public API);
- read results from what the user sees (the rendered page) and what was saved;
- recreate real situations when the app refuses a setup directly (enter a code while it's valid, then expire it);
- move the clock with a library (freezegun in Python) for rules about time.

Run the scenarios. **Most should fail.** For each one that passes, explain why: either the behavior already matches, or it passes by accident and must later pass for the right reason (in one run, a scenario passed only because the old code ignored expiry dates).

Then add the step code and the environment file to the lock (stage 2).

**Handoff:** the person reruns the scenarios, saves the red run as evidence (for example `behave -f plain -o verification/evidence/<change>-red-run.txt`), and commits the step code, the updated lock and the red run.

## 6. Hand over the prompt for the change

Fill in the step 4 prompt in `references/templates.md` and give it to the person. It goes to a **fresh agent session that has none of these skills**. If the skills came from a plugin, tell the person to turn it off first (for example `claude plugin disable <plugin>`) and back on for verify-change. Repeat that reminder with every revision prompt, not only the first. In the prompt:
- what "done" means: every scenario passes; every changed characterization line traces to a rule; the existing tests pass;
- the locked files, and that existing tests must not be edited;
- never approve, never decide an open case (ask instead);
- any security rule the map implies;
- what must not change;
- the report it owes: results, changed lines by rule, side effects, and behavior the rules don't cover.

After the change, the next step is **verify-change**.

## Spec tools by language

| Language | Specs | Moving the clock |
|---|---|---|
| Python | behave, pytest-bdd | freezegun, time-machine |
| JavaScript / TypeScript | Cucumber.js | Jest or Sinon fake timers |
| Java / Kotlin | Cucumber-JVM | an injected `java.time.Clock` |
| C# / VB.NET | Reqnroll (SpecFlow's successor) | `TimeProvider` (.NET 8+) or an injected clock |
| C / C++ | cucumber-cpp | an injected clock |
| PHP | Behat | Carbon's `setTestNow`, or an injected clock |
| Ruby | Cucumber | Timecop, or Rails' `travel_to` |
| Go | godog | an injected clock |

Where the app reads the system clock directly and the language has no way to fake it, the change may need a small seam (an injectable clock). Tell the person; that's a change to the app, so it belongs in the spec.

## References

- `references/templates.md`: the example map, the Claude Code lock, and the step 3 and step 4 prompts.
- `references/python-behave.md`: behave with Django (without behave_django), and freezegun. Read it for Python repos.
