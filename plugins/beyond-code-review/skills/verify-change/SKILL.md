---
name: verify-change
description: Verify a change an AI agent made, through behavior and evidence instead of reading every line. Reruns the spec, characterization and existing tests; traces every changed approved line to a rule; runs mutation testing on the changed code with the spec included; turns surviving mutants into gaps or business questions; and records the evidence. Use this whenever someone wants to check, review, verify or accept an agent's change, asks whether an agent's change is safe to merge, wants to review a characterization or approval-test diff after a change, or wants to run mutation testing on new code. Steps 5–6 of the Beyond Code Review process (and the checks that end step 4), after characterize-code and specify-change.
---

# Verify a change

Judge an agent's change by what it does, not by how it reads. Three things tell you:
1. **The spec:** do the examples the business decided all pass?
2. **The characterization:** did behavior change only where a rule says it should?
3. **Mutation:** would the tests notice if the new code were broken?

You run the checks and draft the findings. The person decides, approves and commits.

This skill finishes step 4 (checking what the change did) and covers steps 5 and 6.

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

Run this in a different session from the one that made the change. A session that checks its own work is grading itself.

## Ground rules

- **The implementing agent's report is not evidence, and neither is yours.** Check the files and rerun everything. Give the person the commands and expected results, so they rerun them too before committing.
- **Never approve.** The person approves the changed characterization output.
- **Never answer a business question.** Behavior the rules don't cover goes to the person as a question, with the options you see.
- **The spec changes first.** When review raises a question and the person decides it: update the example map and the feature file, add a failing example, then have the implementing agent revise the code.
- **Be suspicious of perfect scores.** Run the mutation baseline. A 100% kill rate in seconds usually means the tests never ran.
- **The person runs the process.** If they change the order or scope of a step ("lock first, steps later"), follow it. If you disagree, say why and ask; never reorder on your own, even for a good reason.
- **Stop at every handoff.** A handoff ends your turn. Wait for the person to review and commit before starting the next step, even when the next step looks obvious.

## What changed (end of step 4)

Run `git status` and `git diff --stat`:
- Only application code should have changed.
- Locked files (feature file, step code, characterization tests, approved files, evidence, the lock) must be untouched.
- Existing tests must not have been edited.

Then read the diff for design, not just correctness. Look for duplicated logic and leftovers. In one run, the agent kept a second copy of the old pricing math only so fewer approved lines would change. That kept the diff small and the code worse. Flag it; the person decides.

## Run every check

- **The spec:** every scenario should pass. Name any that pass for a different reason than before (for example, one that used to pass by accident).
- **The existing tests:** they should still pass.
- **The characterization tests:** they're expected to fail where behavior changed, leaving received files.

## Trace every changed line to a rule

Compare each received file with its approved file, line by line. Do it with a short script, not by eye, and match fields exactly. A regex for `total=` also matches `subtotal=`. For each changed line:
- **Which fields changed?** Only fields a rule speaks about should change. Inputs, stock, addresses, redirects and anything else outside the rules must be identical.
- **Which rule explains it?** A changed line with no rule behind it is a regression, or an undecided behavior (a question for the person).
- **Invariants:** check them across every line. In one run, "the page total equals the charged total" went from 32 mismatches to 0.

Report the changed lines grouped by rule, plus anything that traces to no rule. Also note lines that differ for an honest technical reason the rules imply (a cent lost to float error, now fixed).

## Review findings go to the person

First read the implementing agent's report from `change-report.md` in the code folder (ask the person for it if the file is missing), especially "behavior the rules don't cover", side effects, and any questions it asked with the person's answers. You run in a separate session and can't see it otherwise. **Answers the person gave the implementing agent are decisions:** they go into the example map and feature file before approval, or nothing tests them. Never tell the person nothing is left undecided until you've read it.

Then look for **recorded outputs outside the tests** that the change makes stale: fixture files, snapshots, golden-master text (search the repo for an old output line that changed). In one run, a TextTest fixture still held the old results.

Bring the person what the review raised, with options and consequences:
- **Gaps in the rules:** "The saved totals never expire. A page seen days ago still sets the price."
- **The agent's own questions:** "A failed submission restarts the 30 minutes. Repeated failures could hold an old price forever."
- **Design smells:** duplicated logic kept to shrink the diff.
- **Side effects outside the blast radius:** "The order history page still uses the old math." These become follow-ups unless the person pulls them in.

For each decision, the spec changes first (with **specify-change**, or directly if the person prefers). Then a revision prompt goes to the implementing agent, in a fresh session with the plugin turned off again: what the business decided, the same rules in one line, and the same report, plus lines that differ from its last report. Repeat the checks above on the revision.

## Break it on purpose (step 5)

**Stop before this section until the person has committed the code alone.** The evidence measures a commit, so report the step 4 checks, hand off for the commit, and start mutation only after. Say "Step 5" when you start. Then run mutation testing on each changed function, **with the spec included** (characterization tests plus scenarios). For Python, use the repo's copy of `characterization_evidence.py` (from characterize-code) with `--with-behave`; see `references/python.md`.

Why the spec must be included: the characterization tests can't see behavior that only appears between steps, such as what was saved between showing a page and submitting it. Mutation with the characterization tests alone left 24 survivors in one run; most were things only the spec tests. With the spec included, the survivors left are the real findings.

Line numbers changed with the code, so carry the earlier triage calls forward to the new lines first (`references/python.md`). Then sort the rest:
- **No difference:** nothing outside can see it.
- **Gap:** add an example or a case, then rerun.
- **Undecided behavior:** a survivor in new code that no rule covers usually means the implementing agent made a business decision nobody wrote down. Ask the person "Who decided that?", in concrete terms. In one run: "Refreshing the page within 30 minutes: show the current price, or keep the saved one?" When they decide, add an example so the decision is tested, even if the code already does what they chose.

**Check your own checks.** Before claiming a mutant is caught by hand, make sure the tests pass on the unchanged code in the same setup. A stale approved file makes every change look caught.

**Handoff:** the person settles the triage, approves the changed characterization output (renames received to approved), reruns everything, and commits the approved files and evidence together.

## Record (step 6)

Make sure the repo's evidence folder (for example `verification/evidence/`) holds:
- the characterization reports and triage, before and after the change
- `change-report.md`, moved into the evidence folder with the rest
- the example map, with every question, who raised it and the answer
- the red run

Then write a short summary for the person. Use the template in `references/python.md`, which works for any language:
- before and after numbers: the invariant (for example shown vs. charged), scenarios passing, and mutation kill rates for the existing tests vs. characterization plus spec
- the business questions decided, and where each came from (the example map, review, the agent, mutation)
- follow-ups found along the way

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

**For step 6,** the next steps you give the person are, each on its own: confirm the triage; run the evidence script themselves (before approving, because it needs the received files); approve the named characterization files, keeping them read-only (only the tests the change touched, never other received files in the folder); rerun the tests; commit the approved files, evidence and triage. Then write the summary.

## Tools by language

| Language | Specs | Mutation |
|---|---|---|
| Python | behave, pytest-bdd | Cosmic Ray (mutmut 3 skips decorated functions) |
| JavaScript / TypeScript | Cucumber.js | Stryker |
| Java / Kotlin | Cucumber-JVM | PIT (Pitest) |
| C# / VB.NET | Reqnroll (SpecFlow's successor) | Stryker.NET |
| C / C++ | cucumber-cpp | Mull (needs a Clang build) |
| PHP | Behat | Infection |
| Ruby | Cucumber | mutant (free for open source; commercial code needs a paid license) |
| Go | godog | Gremlins, go-mutesting |

To include the spec in mutation, make the mutation tool's test command run both the characterization tests and the scenarios.

## References

- `references/python.md`: running the evidence script after a change, Cosmic Ray with behave, carrying triage forward, a script for comparing received with approved files, and the run summary template.
