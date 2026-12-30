---
name: characterize-code
description: Pin down what existing code does today with characterization (approval, golden-master) tests, and produce evidence a person can approve on, before an agent or anyone changes the code. Picks targets by complexity and coverage, writes combination approval tests, and reports branch coverage and mutation testing before and after. Use this whenever someone wants to lock down, characterize or put a safety net around legacy or untested code before a change, asks for approval tests or golden-master tests, wants to know how well the existing tests would catch a change, or is about to let an AI agent change code that has few tests. Steps 0–1 of the Beyond Code Review process; specify-change and verify-change cover the later steps.
---

# Characterize code

Record what the code does today, so any change in behavior shows up as a diff a person can read. A characterization test doesn't judge behavior; it records it, quirks included. Its value depends on two things: inputs that reach every behavior, and output that shows every effect. The evidence (complexity, branch coverage, mutation) tells the person whether the test has both, so they can approve with confidence.

This skill covers steps 0 and 1.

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

## Ground rules

- **Never approve.** Leave the `.received` files for the person. Approving means "this is what the code does today," and only a person can say that.
- **Never answer a business question.** If a survivor or a behavior only matters under a condition nobody has decided ("can stock go negative?"), write the question down and ask.
- **Test code never calculates answers.** Helpers set up data, drive the code and read back what happened. A helper that computes an expected value is a second implementation.
- **Your report is not evidence.** Give the person exact commands and expected results, so they can rerun everything before they commit.
- **Be suspicious of perfect scores.** A 100% mutation kill rate in seconds usually means the tests never ran. Always run a baseline first.
- **The person runs the process.** If they change the order or scope of a step ("lock first, steps later"), follow it. If you disagree, say why and ask; never reorder on your own, even for a good reason.
- **Stop at every handoff.** A handoff ends your turn. Wait for the person to review and commit before starting the next step, even when the next step looks obvious.

## Set up (step 0)

- **Start by showing the person the map:** the seven steps, the four tabs and which folder to start agent tabs from (see "Where this fits"). Keep it to a few lines.
- **Received files stay out of git.** If `.gitignore` doesn't exclude `*.received.txt`, offer to add the line. In one run, four received files were committed with the approval.
- **Ticket:** ask once whether there's a ticket for this change. If there is, keep its ID for commit messages and evidence file names, and check recent commits (`git log --oneline -10`) for the team's format (`PROJ-123: ...`, `[PROJ-123] ...`, Conventional Commits). If the person gave a ticket ID or a link and you have a tool that can read it, read the ticket for the change.
- **Branch:** if the person is already on a branch for this run, use it. Otherwise ask before creating one. Work in an isolated environment if the person has one, and never point the app at production data.
- **Check the tools** the process needs in the project's own environment: an approval-testing library, coverage with branches, a complexity tool and a mutation tool now, and a BDD tool for step 3 (see "Tools by language"). List what's missing and **ask before installing anything**. Install into the project's environment only (its virtual environment, `node_modules`, build file and so on), never globally. Then offer to add them to the project's dev dependencies, so the next person gets them too; that's the person's call.
- Run the existing tests and record the result.
- Find the **blast radius**: the functions the coming change will touch, plus anything that shares their logic or their data. For example, if two pages each compute a price, characterize both, even if the change only means to fix one: the other's behavior must hold, or change on purpose.
- Look for **other consumers of the same output**: recorded outputs and fixture files (a TextTest suite, snapshot files, golden-master text), reports, exports, other services. The change will break them too, and they're easy to miss because nothing calls them. In one run, a TextTest fixture shared with other language versions went unnoticed until after the change. List them for the person, who decides whether they're in scope.

## Pick targets

Measure **complexity** and **coverage from the existing tests** for the functions in the blast radius. Complex and barely tested is where a change slips through unnoticed. Characterize only the blast radius, not the whole system.

**Choose where to call each target:** the lowest level where **every effect is visible**. That's the function itself if it returns or exposes everything it does; otherwise the nearest entry point that shows the rest (a web view through a test client, a CLI, a public API). In one run, a checkout's redirects, cleared cart and stock counts only showed through the view. Tell the person which level you chose and why, and let them confirm before you write the test.

## Write the combination approval test

Use ApprovalTests' `verify_all_combinations` or the equivalent in the repo's language, one test per target or per decision.

**Choose inputs:**
- **Group inputs by the decision they feed,** and cross them only within a group. When validation stops a request before pricing runs, validation inputs and pricing inputs don't interact. Crossing everything explodes (tens of thousands of cases); grouping keeps it to hundreds. The split is an assumption, and coverage and mutation check it.
- **Cover each side of every condition:** the limit, just inside, just outside.
- **Pick values that can tell operations apart.** With quantity 1, `price * qty`, `price / qty` and `price ** qty` all give the same answer. A counter starting at 2 gives 3 for `+ 1`, `| 1` and `^ 1`; starting at 3 tells them apart.
- **Include order-dependent cases,** such as an invalid item before a valid one. "Skip it" and "stop at it" behave differently.
- **Use readable labels,** not raw values ("501 chars", "just over a week"), so a person can read the approved file.

**Record every effect,** not just the return value: what was saved, what was counted (before → after), where the user was sent, what was cleared, which messages appeared, what the page showed. Branchless effects (a decorator, a redirect, clearing a cart, a default value) are invisible to branch coverage and often to mutation, so the only defense is to put them in the output.

**Keep the count readable.** The person reads every line before approving. When a case adds no coverage and kills no extra mutant, drop it. Report the number of cases per test, so the person can push back. In one run, 560 cases killed the same mutants as 247.

**Record money the way the app does.** Never print raw floats (`1.5090000000000003`), and never round in the test yourself: your rounding can hide the cent this change is about. Instead:
- amounts the customer sees: use the app's own formatting (its template filter or money function), so the line shows what the page shows;
- amounts stored on a record: print them as stored;
- when the raw value and what the customer sees differ, show both on the line, for example `$1.51 (raw 1.5090000000000003)`.

In one run, the agent rounded to two places in the test, and only the person's review caught it.

**Keep the output stable:** describe times ("45–60 min ahead") instead of printing them, and isolate each case (for example one database savepoint per case, rolled back). Run the test twice to check.

## Run the evidence before anyone approves

Run the test to produce the received files. Existing tests that already fail on unchanged code can't detect a change, so report their mutation result as "none" rather than running it.

Run approval tests with the diff tool turned off (see "Handing off"); the evidence script does this for its own runs.

**Mind the machine.** Mutation is slow and uses every worker you give it. Run one evidence job at a time unless the person agrees to more, and keep `--workers` at half the CPUs or less. Say how long you expect it to take before you start.

Then report, for each target, with the existing tests and the characterization test side by side:

| Measure | Question it answers |
|---|---|
| Cyclomatic complexity | How much behavior is there to pin down? Fewer distinct behaviors than the complexity can't be complete. |
| Branch coverage (not only lines) | Did every decision go both ways? In one run, lines reached 100% while a branch went untested. |
| Mutation testing | Would the test notice if the code changed? The strongest check. |

The mutation baseline is the received files, because nothing is approved yet. Run it in a scratch copy where the received files stand in as approved, so the real approved files are never touched.

For Python, `scripts/characterization_evidence.py` does all of this. Copy it into the repo (for example `verification/scripts/`) so the evidence can be rerun later, including by verify-change. See `references/python-django.md`. For other languages, see "Tools by language" below.

## Suggest a call on each surviving mutant

- **Gap:** the change is visible from outside and no case catches it. Add or adjust a case, rerun the test and the evidence.
- **No difference:** nothing outside can see the change (`== 'POST'` → `>= 'POST'`, or a change that only affects a log line).
- **Business question:** it only matters under an undecided condition. Ask.

Keep closing gaps until every survivor is "no difference" or a question for the person. Record the calls in a triage file (`references/triage.md`), so they survive reruns and the report can show them.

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

**At the end of step 1,** give the person, in the format above:
- the received files, by name, and what to look for in them;
- the evidence report: complexity, coverage and kill rate, existing tests vs. yours, every survivor with your suggested call, and the number of cases;
- the triage file, for them to confirm or change;
- the quirks you found, as candidates for step 2, and other consumers of the output (fixture files) with the question of whether they're in scope;
- as next steps: confirm the triage; rerun the evidence (their own run, before approving, because it needs the received files); approve the named files, keeping them read-only; rerun the tests; commit the tests, approved files, evidence and triage together;
- THEN: step 2, `specify-change`, in the same tab.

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
