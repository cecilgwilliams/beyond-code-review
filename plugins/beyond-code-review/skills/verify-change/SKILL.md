---
name: verify-change
description: Verify a change an AI agent made, through behavior and evidence instead of reading every line. Reruns the spec, characterization and existing tests; traces every changed approved line to a rule; runs mutation testing on the changed code with the spec included; turns surviving mutants into gaps or business questions; and records the evidence. Use this whenever someone wants to check, review, verify or accept an agent's change, asks whether an agent's change is safe to merge, wants to review a characterization or approval-test diff after a change, or wants to run mutation testing on new code. Step 4 of the Beyond Code Review process, after characterize-code and specify-change.
---

# Verify a change

Judge an agent's change by what it does, not by how it reads. Three things tell you:
1. **The spec:** do the examples the business decided all pass?
2. **The characterization:** did behavior change only where a rule says it should?
3. **Mutation:** would the tests notice if the new code were broken?

You run the checks and draft the findings. The person decides, approves and commits.

This is the last step of the Beyond Code Review process:
1. **characterize-code**: record today's behavior
2. **specify-change**: the business decides what must change; a feature file says so
3. *the change itself*, made by an agent from a prompt, without these skills
4. **verify-change** (this skill): check the change, break it on purpose, record

Run this in a different session from the one that made the change. A session that checks its own work is grading itself.

## Ground rules

- **The implementing agent's report is not evidence, and neither is yours.** Check the files and rerun everything. Give the person the commands and expected results, so they rerun them too before committing.
- **Never approve.** The person approves the changed characterization output.
- **Never answer a business question.** Behavior the rules don't cover goes to the person as a question, with the options you see.
- **The spec changes first.** When review raises a question and the person decides it: update the example map and the feature file, add a failing example, then have the implementing agent revise the code.
- **Be suspicious of perfect scores.** Run the mutation baseline. A 100% kill rate in seconds usually means the tests never ran.
- **The person runs the process.** If they change the order or scope of a step ("lock first, steps later"), follow it. If you disagree, say why and ask; never reorder on your own, even for a good reason.
- **Stop at every handoff.** A handoff ends your turn. Wait for the person to review and commit before starting the next step, even when the next step looks obvious.
- **Run approval tests non-interactively,** and make every command you give the person do the same. See characterize-code, step 4.

## 1. What changed

Run `git status` and `git diff --stat`:
- Only application code should have changed.
- Locked files (feature file, step code, characterization tests, approved files, evidence, the lock) must be untouched.
- Existing tests must not have been edited.

Then read the diff for design, not just correctness. Look for duplicated logic and leftovers. In one run, the agent kept a second copy of the old pricing math only so fewer approved lines would change. That kept the diff small and the code worse. Flag it; the person decides.

## 2. Run every check

- **The spec:** every scenario should pass. Name any that pass for a different reason than before (for example, one that used to pass by accident).
- **The existing tests:** they should still pass.
- **The characterization tests:** they're expected to fail where behavior changed, leaving received files.

## 3. Trace every changed line to a rule

Compare each received file with its approved file, line by line. Do it with a short script, not by eye, and match fields exactly. A regex for `total=` also matches `subtotal=`. For each changed line:
- **Which fields changed?** Only fields a rule speaks about should change. Inputs, stock, addresses, redirects and anything else outside the rules must be identical.
- **Which rule explains it?** A changed line with no rule behind it is a regression, or an undecided behavior (a question for the person).
- **Invariants:** check them across every line. In one run, "the page total equals the charged total" went from 32 mismatches to 0.

Report the changed lines grouped by rule, plus anything that traces to no rule. Also note lines that differ for an honest technical reason the rules imply (a cent lost to float error, now fixed).

## 4. Review findings go to the person

First ask the person for the implementing agent's report, and read its "behavior the rules don't cover" and side effects. You run in a separate session and can't see it otherwise. Never tell the person nothing is left undecided until you've read it.

Then look for **recorded outputs outside the tests** that the change makes stale: fixture files, snapshots, golden-master text (search the repo for an old output line that changed). In one run, a TextTest fixture still held the old results.

Bring the person what the review raised, with options and consequences:
- **Gaps in the rules:** "The saved totals never expire. A page seen days ago still sets the price."
- **The agent's own questions:** "A failed submission restarts the 30 minutes. Repeated failures could hold an old price forever."
- **Design smells:** duplicated logic kept to shrink the diff.
- **Side effects outside the blast radius:** "The order history page still uses the old math." These become follow-ups unless the person pulls them in.

For each decision, the spec changes first (with **specify-change**, or directly if the person prefers). Then a revision prompt goes to the implementing agent, in a fresh session with the plugin turned off again: what the business decided, the same rules in one line, and the same report, plus lines that differ from its last report. Repeat steps 1–3 on the revision.

## 5. Break it on purpose

The evidence script measures a commit, so ask the person to commit the code alone first. Then run mutation testing on each changed function, **with the spec included** (characterization tests plus scenarios). For Python, use the repo's copy of `characterization_evidence.py` (from characterize-code) with `--with-behave`; see `references/python.md`.

Why the spec must be included: the characterization tests can't see behavior that only appears between steps, such as what was saved between showing a page and submitting it. Mutation with the characterization tests alone left 24 survivors in one run; most were things only the spec tests. With the spec included, the survivors left are the real findings.

Line numbers changed with the code, so carry the earlier triage calls forward to the new lines first (`references/python.md`). Then sort the rest:
- **No difference:** nothing outside can see it.
- **Gap:** add an example or a case, then rerun.
- **Undecided behavior:** a survivor in new code that no rule covers usually means the implementing agent made a business decision nobody wrote down. Ask the person "Who decided that?", in concrete terms. In one run: "Refreshing the page within 30 minutes: show the current price, or keep the saved one?" When they decide, add an example so the decision is tested, even if the code already does what they chose.

**Check your own checks.** Before claiming a mutant is caught by hand, make sure the tests pass on the unchanged code in the same setup. A stale approved file makes every change look caught.

**Handoff:** the person settles the triage, approves the changed characterization output (renames received to approved), reruns everything, and commits the approved files and evidence together.

## 6. Record

Make sure the repo's evidence folder (for example `verification/evidence/`) holds:
- the characterization reports and triage, before and after the change
- the example map, with every question, who raised it and the answer
- the red run

Then write a short summary for the person. Use the template in `references/python.md`, which works for any language:
- before and after numbers: the invariant (for example shown vs. charged), scenarios passing, and mutation kill rates for the existing tests vs. characterization plus spec
- the business questions decided, and where each came from (the example map, review, the agent, mutation)
- follow-ups found along the way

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
