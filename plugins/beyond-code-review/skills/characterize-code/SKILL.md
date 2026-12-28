---
name: characterize-code
description: Pin down what existing code does today with characterization (approval, golden-master) tests, and produce evidence a person can approve on, before an agent or anyone changes the code. Picks targets by complexity and coverage, writes combination approval tests, and reports branch coverage and mutation testing before and after. Use this whenever someone wants to lock down, characterize or put a safety net around legacy or untested code before a change, asks for approval tests or golden-master tests, wants to know how well the existing tests would catch a change, or is about to let an AI agent change code that has few tests. Step 1 of the Beyond Code Review process; specify-change and verify-change cover the later steps.
---

# Characterize code

Record what the code does today, so any change in behavior shows up as a diff a person can read. A characterization test doesn't judge behavior; it records it, quirks included. Its value depends on two things: inputs that reach every behavior, and output that shows every effect. The evidence (complexity, branch coverage, mutation) tells the person whether the test has both, so they can approve with confidence.

This is step 1 of the Beyond Code Review process:
1. **characterize-code** (this skill): record today's behavior
2. **specify-change**: the business decides what must change; a feature file says so
3. *the change itself*, made by an agent from a prompt, without these skills, so it never sees how it will be judged
4. **verify-change**: check the change against both, break it on purpose, record

## Ground rules

- **Never approve.** Leave the `.received` files for the person. Approving means "this is what the code does today," and only a person can say that.
- **Never answer a business question.** If a survivor or a behavior only matters under a condition nobody has decided ("can stock go negative?"), write the question down and ask.
- **Test code never calculates answers.** Helpers set up data, drive the code and read back what happened. A helper that computes an expected value is a second implementation.
- **Your report is not evidence.** Give the person exact commands and expected results, so they can rerun everything before they commit.
- **Be suspicious of perfect scores.** A 100% mutation kill rate in seconds usually means the tests never ran. Always run a baseline first.
- **The person runs the process.** If they change the order or scope of a step ("lock first, steps later"), follow it. If you disagree, say why and ask; never reorder on your own, even for a good reason.
- **Stop at every handoff.** A handoff ends your turn. Wait for the person to review and commit before starting the next step, even when the next step looks obvious.

## 1. Set up

- Work on a new branch, in an isolated environment if the person has one. Never point the app at production data.
- Run the existing tests and record the result.
- Find the **blast radius**: the functions the coming change will touch, plus anything that shares their logic or their data. For example, if two pages each compute a price, characterize both, even if the change only means to fix one: the other's behavior must hold, or change on purpose.
- Look for **other consumers of the same output**: recorded outputs and fixture files (a TextTest suite, snapshot files, golden-master text), reports, exports, other services. The change will break them too, and they're easy to miss because nothing calls them. In one run, a TextTest fixture shared with other language versions went unnoticed until after the change. List them for the person, who decides whether they're in scope.

## 2. Pick targets

Measure **complexity** and **coverage from the existing tests** for the functions in the blast radius. Complex and barely tested is where a change slips through unnoticed. Characterize only the blast radius, not the whole system.

## 3. Write the combination approval test

Use ApprovalTests' `verify_all_combinations` or the equivalent in the repo's language, one test per target or per decision.

**Choose inputs:**
- **Group inputs by the decision they feed,** and cross them only within a group. When validation stops a request before pricing runs, validation inputs and pricing inputs don't interact. Crossing everything explodes (tens of thousands of cases); grouping keeps it to hundreds. The split is an assumption, and coverage and mutation check it.
- **Cover each side of every condition:** the limit, just inside, just outside.
- **Pick values that can tell operations apart.** With quantity 1, `price * qty`, `price / qty` and `price ** qty` all give the same answer. A counter starting at 2 gives 3 for `+ 1`, `| 1` and `^ 1`; starting at 3 tells them apart.
- **Include order-dependent cases,** such as an invalid item before a valid one. "Skip it" and "stop at it" behave differently.
- **Use readable labels,** not raw values ("501 chars", "just over a week"), so a person can read the approved file.

**Record every effect,** not just the return value: what was saved, what was counted (before → after), where the user was sent, what was cleared, which messages appeared, what the page showed. Branchless effects (a decorator, a redirect, clearing a cart, a default value) are invisible to branch coverage and often to mutation, so the only defense is to put them in the output.

**Keep the output stable:** describe times ("45–60 min ahead") instead of printing them, and isolate each case (for example one database savepoint per case, rolled back). Run the test twice to check.

## 4. Run the evidence before anyone approves

Run the test to produce the received files. Existing tests that already fail on unchanged code can't detect a change, so report their mutation result as "none" rather than running it.

**Run approval tests non-interactively.** On a failure, ApprovalTests opens a diff tool if it finds one. Mutation runs the tests hundreds of times, so on the person's own machine that means hundreds of windows. When you run tests as an agent, ApprovalTests usually prints text instead, so you won't see the problem. Any command you give the person must turn the diff tool off too. In Python, set `APPROVAL_TESTS_USE_REPORTER=approvaltests.reporters.python_native_reporter.PythonNativeReporter`; the evidence script sets it for its own runs. Then report, for each target, with the existing tests and the characterization test side by side:

| Measure | Question it answers |
|---|---|
| Cyclomatic complexity | How much behavior is there to pin down? Fewer distinct behaviors than the complexity can't be complete. |
| Branch coverage (not only lines) | Did every decision go both ways? In one run, lines reached 100% while a branch went untested. |
| Mutation testing | Would the test notice if the code changed? The strongest check. |

The mutation baseline is the received files, because nothing is approved yet. Run it in a scratch copy where the received files stand in as approved, so the real approved files are never touched.

For Python, `scripts/characterization_evidence.py` does all of this. Copy it into the repo (for example `verification/scripts/`) so the evidence can be rerun later, including by verify-change. See `references/python-django.md`. For other languages, see "Tools by language" below.

## 5. Suggest a call on each surviving mutant

- **Gap:** the change is visible from outside and no case catches it. Add or adjust a case, rerun the test and the evidence.
- **No difference:** nothing outside can see the change (`== 'POST'` → `>= 'POST'`, or a change that only affects a log line).
- **Business question:** it only matters under an undecided condition. Ask.

Keep closing gaps until every survivor is "no difference" or a question for the person. Record the calls in a triage file (`references/triage.md`), so they survive reruns and the report can show them.

## 6. Hand off

Give the person:
- the received files, and what to look for in them;
- the evidence report: complexity, coverage and kill rate, before and after, plus every survivor with your suggested call;
- the quirks you found (negative totals, two prices for one cart), as candidates for the change;
- the commands to approve and commit.

The person reads, settles the triage, approves (renames received to approved) and commits the tests, approved files, evidence and triage together. Then the next step is **specify-change**.

## Tools by language

| Language | Approval tests | Branch coverage | Complexity | Mutation |
|---|---|---|---|---|
| Python | ApprovalTests (`verify_all_combinations`) | coverage.py / pytest-cov `--cov-branch` | radon, lizard | Cosmic Ray (mutmut 3 skips decorated functions) |
| JavaScript / TypeScript | ApprovalTests.js (`approvals`), Jest snapshots | c8, Istanbul | lizard, ESLint `complexity` | Stryker |
| Java / Kotlin | ApprovalTests.Java | JaCoCo | lizard, PMD | PIT (Pitest) |
| C# / VB.NET | ApprovalTests.Net, Verify | Coverlet | lizard, Roslyn analyzers | Stryker.NET |
| C / C++ | ApprovalTests.cpp | gcov/gcovr, llvm-cov | lizard | Mull (needs a Clang build) |
| PHP | ApprovalTests.php | PHPUnit with Xdebug (path coverage) or PCOV | lizard, PHPMD | Infection |
| Ruby | approvals gem | SimpleCov (branch coverage on) | lizard, flog | mutant (free for open source; commercial code needs a paid license) |
| Go | go-approval-tests (`VerifyAllCombinationsFor2`) | `go test -cover` (statements only; no branch coverage) | lizard, gocyclo | Gremlins, go-mutesting |

lizard covers complexity for all of these with one tool. Where a language lacks branch coverage (Go) or mutation is hard to set up, lean harder on the others, and say so in the evidence.

Whatever the tools, the evidence contains the same things: complexity, branch coverage before and after, the kill rate before and after, and every survivor with a call.

## References

- `references/python-django.md`: Python and Django specifics. Read it for any Python repo.
- `references/triage.md`: the triage file format.
- `scripts/characterization_evidence.py`: the evidence script for Python repos.
