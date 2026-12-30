---
name: specify-change
description: Turn a change into business rules and examples the business has decided, before an AI agent writes the code. Drafts an example map (rules, sharp examples, open questions), gets the person's decisions, writes a Gherkin feature file and step code, locks the spec and tests against agent edits, confirms a red run, and hands over a prompt for the agent that makes the change. Use this whenever someone wants to specify a change by example, run example mapping, write a feature file or BDD scenarios for a change, turn a bug or quirk into rules, prepare a spec or prompt before letting an agent change code, or lock tests so an agent can't edit them. Steps 2–3 of the Beyond Code Review process, after characterize-code.
---

# Specify a change

Decide what must change before anyone changes it, in examples the business agrees with. Agents are good at spotting the open questions in a change and bad at knowing the answers, because the answers are business decisions. This skill gets the questions asked and answered, turns the answers into executable examples, and locks them so the agent making the change can't move the goalposts.

This skill covers steps 2 and 3, and hands over the prompt for step 4.

## Where this fits

The Beyond Code Review process has seven steps. The person has a one-page handout with the same numbers, so use these numbers, and only these, whenever you mention a step:

| Step | What happens | Done by | Tab |
|---|---|---|---|
| 0 | Set up: a branch, and one sentence on what's changing | the person, with characterize-code | Characterize & specify |
| 1 | Characterize: record today's behavior; the person approves it | characterize-code | Characterize & specify |
| 2 | Specify: the business decides the rules; a feature file says so | specify-change | Characterize & specify |
| 3 | Glue and red run: step code; the new examples fail on today's code | specify-change | Characterize & specify |
| 4 | The change: a fresh session **without these skills**, so it never sees how it will be judged. Then the person checks what changed and runs both test suites | the implementing agent | Change |
| 5 | Break it on purpose: mutation with the spec included; "Who decided that?" | verify-change | Verify |
| 6 | Record: evidence, decisions, summary | verify-change | Verify |

The person works in four terminal tabs: **Shell** (everything the person runs: git, tests, approvals), **Characterize & specify**, **Change** (plugin off) and **Verify**. Agent tabs start from the folder that holds the lock (see specify-change), usually the folder with the code and its tests.

If the code isn't characterized yet, suggest characterize-code first. A spec says what must change; characterization says what must not.

## Ground rules

- **Never answer a business question.** Write each one down with the options you see, explain what each option would mean, and ask. Record the answer in the person's words.
- **Examples come from decisions, not from the code.** Today's behavior goes in the "today" column; the expected column comes from the business.
- **Step code acts as a user.** It drives the real entry points and reads what a user sees and what was saved. It never calls the code under change directly.
- **Your report is not evidence.** The person reruns the red run before committing.
- **The person runs the process.** If they change the order or scope of a step ("lock first, steps later"), follow it. If you disagree, say why and ask; never reorder on your own, even for a good reason.
- **Stop at every handoff.** A handoff ends your turn. Wait for the person to review and commit before starting the next step, even when the next step looks obvious.
- **The lock applies to you too.** Once the spec is locked, change it by writing a patch for the person to review and apply. Never edit a locked file with a shell command.

## Draft the example map (step 2)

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

## Ask, and record the decisions

Ask the questions together, and keep a decisions table: question, the person's answer, the rule it became. For each answer, point out its consequences before moving on:
- "Cutting off cents everywhere changes the cart page too."
- "Using what the customer saw means storing it on the server, never trusting it from the form."

Turn each decision into a rule with at least one example.

Questions keep arriving after this step: from reviewing the agent's code, from the agent itself, and from mutation in verify-change. Each one goes into the same table with its source. The map and the feature file change first, then the code.

## Write the feature file

Write Gherkin in business language from the map, with no code:
- a Background for shared setup, in plain words ("10% off, expired yesterday");
- a Scenario Outline with an Examples table per rule where rows share a shape;
- separate scenarios where the check differs (what was listed, what was counted, what happens after time passes);
- both sides of every limit (29 and 31 minutes), plus the case that could stretch it (a failed attempt in between).

**Handoff:** the person reads the map and the feature file and commits them. Stop here.

## Lock

Lock in two stages, so the spec is protected while the steps are written:
1. **Now:** the feature file, the characterization tests, the approved files, the evidence and the lock itself. Leave the step folder and the environment file unlocked, because step 3 writes them.
2. **After the red run:** add the step folder and the environment file.

**With Claude Code,** the lock is `.claude/settings.json` (templates for both stages are in `references/templates.md`). Claude Code reads it from the folder the session starts in, so if the code lives in a subfolder and sessions start there, the lock goes there too. Tell the person which folder to start every agent tab from. **With another agent,** use its own setting for blocking file edits; if it has none, make the files read-only and add a CI check that fails if they change. A lock on file edits doesn't block shell commands, so `git status` after every step is the backstop.

**Handoff:** the person commits the lock. Stop here, even though writing the steps comes next.

## Write the step code, and confirm the red run (step 3)

Write the step definitions, or give a separate session the glue prompt in `references/templates.md`. The steps should:
- drive the app through its real entry points (an HTTP test client, a CLI, a public API);
- read results from what the user sees (the rendered page) and what was saved;
- recreate real situations when the app refuses a setup directly (enter a code while it's valid, then expire it);
- move the clock with a library (freezegun in Python) for rules about time.

Run the scenarios. **Most should fail.** For each one that passes, explain why: either the behavior already matches, or it passes by accident and must later pass for the right reason (in one run, a scenario passed only because the old code ignored expiry dates).

Then add the step code and the environment file to the lock (stage 2).

**Handoff:** the person reruns the scenarios, saves the red run as evidence (for example `behave -f plain -o verification/evidence/<change>-red-run.txt`), and commits the step code, the updated lock and the red run.

## Hand over the prompt for the change (step 4)

Fill in the change prompt in `references/templates.md` and give it to the person. It goes to a **fresh agent session that has none of these skills**. If the skills came from a plugin, tell the person to turn it off first (for example `claude plugin disable <plugin>`) and back on for verify-change. Repeat that reminder with every revision prompt, not only the first. In the prompt:
- what "done" means: every scenario passes; every changed characterization line traces to a rule; the existing tests pass;
- the locked files, and that existing tests must not be edited;
- never approve, never decide an open case (ask instead);
- any security rule the map implies;
- what must not change;
- the report it owes: results, changed lines by rule, side effects, and behavior the rules don't cover, plus any questions it asked and the person's answers. It **saves the report to `change-report.md` in the code folder** (not locked) as well as printing it, so verify-change can read it from another tab.

In the same handoff, give the person what they run **after** the change, in their Shell tab, each as its own numbered step:
1. check what changed (`git status --short`; expect only the application code, plus the new `change-report.md`);
2. run the characterization tests (expect failures only in the tests a rule touches; name them);
3. run the scenarios (expect all to pass);
4. check that `change-report.md` exists and holds the report, including "behavior the rules don't cover" (verify-change reads it from there);
5. commit the code alone.

THEN: step 5, `verify-change`, in the Verify tab, with the plugin turned back on (give the command), from the folder that holds the lock.

## Handing off

A handoff ends your turn. Use this format every time, so the next action is easy to find:

```
DONE: <one line>

YOUR NEXT STEPS (in your Shell tab)
1. <one action>
   <command, alone on its line>
   Expect: <result>
2. ...

THEN: step <n>, <skill, or "the change">, in your <tab> tab
   cd <absolute path of the folder to start from>
   claude
   <what to type>

IF SOMETHING COMES UP: <what-ifs, short, last>
```

**Before anything long** (mutation runs, evidence in scratch, background jobs), say roughly how long it will take, from the mutant count and earlier runs, so the person can do something else. Say when it's done, and say so if it runs well past the estimate.

**A prompt for another session** (the change prompt, a revision prompt) gets its own heading, "Paste this into your <tab> tab," and its own fenced block holding the prompt and nothing else. Put `Expect:` lines and notes before the heading or after a blank line and a new heading, never directly after the block, so the person can see where the copy ends.

**Every handoff is complete.** List every remaining step in full, with its command and `Expect:` line. Never write "steps 3–8 from my earlier handoff": the person shouldn't have to scroll back.

Rules for every command you give the person:
- **One action per numbered step.** Running tests and committing are separate steps; so are reviewing files and approving them. If a step's purpose isn't obvious, add one line of why.
- **Check before every commit.** After `git add`, a separate step: `git status --short`, with an `Expect:` listing exactly the staged files and nothing else. Then the commit.
- **Plain commands.** Write each command out as the person will run it. Don't build commands from shell variables or loops the person has to trust; brace expansion of a few named files is fine.
- **No inline comments** (`# ...`). zsh, the default shell on macOS, treats them as an error. Put the expected result on its own `Expect:` line.
- **Real, absolute paths** in `cd` lines. When a step needs a new session, give `cd` and `claude`, and say why the folder matters: the lock only applies when Claude starts there.
- **Name exact files.** Never glob a whole folder: `tests/approved_files/*.received.txt` also approves files nobody reviewed.
- **Turn off the approval diff tool** before any test command (Python: `export APPROVAL_TESTS_USE_REPORTER=approvaltests.reporters.python_native_reporter.PythonNativeReporter`). On the person's own machine, ApprovalTests otherwise opens a window for every failing run, and mutation runs the tests hundreds of times. When you run tests as an agent, ApprovalTests usually prints text instead, so you won't see the problem.
- **Approving keeps the files read-only:** `chmod u+w` on the approved files, rename received to approved, then `chmod a-w`.
- **The person generates the evidence.** Give the evidence script command. Never hand over reports or triage files from your own scratch copy.
- **Name the tab, never just "me".** Each agent tab is a separate session, so write "tell your Characterize & specify session", not "tell me".
- **Locked files change only by a patch.** Never ask any session to lift, edit or "restore" the lock. A change to a locked file is a patch the person reads and applies.
- **Show before you save.** When you suggest content for a file the person owns (triage calls, decisions), show it for review first. Give the command that saves it only after, as its own step, never one block that both shows and saves.
- **Ticket traceability.** If the person gave a ticket ID at step 0, start every commit message you suggest with it, in the team's format (`PROJ-123: Characterize update_quality`), and put it in every evidence file name (`PROJ-123-update_quality-characterization.md`).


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

- `references/templates.md`: the example map, the Claude Code lock, and the glue prompt (step 3) and the change prompt (step 4).
- `references/python-behave.md`: behave with Django (without behave_django), and freezegun. Read it for Python repos.
