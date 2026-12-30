# The method, by hand

The same steps the skills follow, with any language and tools. Pick an approval-testing tool ([ApprovalTests](https://approvaltests.com) exists for most languages), a coverage tool with branch coverage, a mutation tool and a BDD tool. The skills have a table of tools for eight languages in [`characterize-code`](../plugins/beyond-code-review/skills/characterize-code/SKILL.md).

The `<placeholders>` stand for your project's names and commands.

**Every step:** check what changed before you commit, and check what's staged (`git status --short`) before `git commit`. One commit per step. One branch per run.

## 0. Set up the run

1. Make a branch.
   ```
   git switch -c <branch name>
   ```
2. Write one sentence: what's changing, and what else it could touch. Include anything else that reads the same output: fixture files, snapshots, reports.

## 1. Characterize: record what the code does today

1. Pick the lowest place you can call the code and see **every** effect: the function itself, or the nearest entry point that shows the rest.
2. Write a combination approval test. Choose inputs on **each side of every condition** in the code, and let the tool run every combination. Replace anything that changes between runs (dates, IDs, tokens) with fixed placeholders.
3. Run it with branch coverage. Add inputs until coverage stops rising.
   ```
   <approval test command with branch coverage>
   ```
4. Run mutation testing on the function, with your test and with the existing tests. For each surviving mutant, decide: a gap (add a case) or no difference (nothing outside can see it).
   ```
   <mutation command>
   ```
5. Read the received file. Approve it by renaming it, and make it read-only.
   ```
   mv <file>.received.txt <file>.approved.txt
   chmod a-w <file>.approved.txt
   ```
6. **Watch it fail:** change one condition in the code. The test must fail and show the difference. Undo it.
   ```
   <approval test command>
   git checkout -- <code file>
   ```
7. Commit.
   ```
   git add <test file> <approved file>
   git status --short
   git commit -m "Characterize <function>"
   ```

## 2. Specify: decide the change

1. Map the change with the business: rules, examples, open questions. Answer the questions before anyone changes code.
2. Write the examples in a format the business can read, such as Gherkin. Include examples **far from any limit** (zero, maximum, defaults), and one or two for behavior that must not change.
3. Lock the feature file and the approval test against edits: read-only files, your agent's settings, code owners or a CI check.
   ```
   chmod a-w <feature file>
   ```
4. Commit.
   ```
   git add <feature file> <example map>
   git status --short
   git commit -m "Specify: <change>"
   ```

## 3. Glue and red run

1. Write (or have an agent write) the step code that connects the examples to the code. Expected values come from the examples, never from the code.
2. Check that only the step code is new.
   ```
   git status --short
   ```
3. Run the examples on today's code. Expect: the new ones **fail**. If they pass, they test nothing.
   ```
   <examples command>
   ```
4. Commit.
   ```
   git add <step code folder>
   git status --short
   git commit -m "Glue and red run"
   ```

## 4. Make the change

1. Make the change, or have an agent make it in a fresh session that can't see how it will be judged: make the examples pass without touching tests, examples or approved files.
2. Check that only the application code changed.
   ```
   git status --short
   ```
3. Run both. Expect: the approval test changes only where a rule says it should, and the examples all pass.
   ```
   <approval test command>
   <examples command>
   ```
4. Commit the code alone.
   ```
   git add <changed code files>
   git status --short
   git commit -m "Change: <change>"
   ```

## 5. Break it on purpose

1. Run mutation testing on the changed code, with the examples included. Or change one number or condition by hand: at least one test must fail.
   ```
   <mutation command, running the approval test and the examples>
   ```
2. For each survivor in new code, ask **"Who decided that?"** If the answer changes a rule, change the examples first, then the code.

## 6. Record

1. Approve the approval test's changed output, by name, keeping it read-only.
   ```
   chmod u+w <approved file>
   mv <file>.received.txt <file>.approved.txt
   chmod a-w <approved file>
   ```
2. Commit, and write down what changed, what the tests caught, what they missed, what you decided, and how many attempts it took.
   ```
   git add <approved file>
   git status --short
   git commit -m "Approve <change>"
   ```

## Lock it down

Read-only files, agent settings that block edits to tests and examples, code owners, and a CI check that fails if they change. Checking the diff is the final proof.
