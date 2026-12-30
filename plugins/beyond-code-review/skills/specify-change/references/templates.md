# Templates

## Example map

Save it with the evidence, for example `verification/evidence/<change>-example-map.md`.

```markdown
# Example map: <change name>

Ticket: <ID, if there is one>

**Story:** As a <role>, I <want>, so that <why>.

Drafted by <agent>; rules decided by <person> on <date>.

## Rules and examples

### Rule 1: <one behavior, in business words>
| <inputs...> | Today | Should be |
|---|---|---|
| <sharp, concrete example far from the limits> | <today's result> | **<expected>** |

### Rule 2: ...

## Questions and decisions

| # | Question (and who raised it, when) | Answer (person, date) | Became |
|---|---|---|---|
| 1 | <question, with the options you see> | <answer in their words> | Rule N / out of scope |

## Consequences to confirm
- <what an answer implies elsewhere, for example "changes the cart page too">

## Out of scope
- <what this change won't touch, and follow-ups found along the way>
```

Questions keep arriving after the first draft: from reviewing the agent's code, from the agent itself, and from mutation (verify-change). Add each one to the table with its source, and change the map and the feature file before the code.

## Claude Code lock

`.claude/settings.json`, in the folder where the agent sessions will start. Two stages. (Other agents: use their own setting for blocking edits, or read-only files plus a CI check.)

**Stage 1, before the step code is written:**

```json
{
  "permissions": {
    "deny": [
      "Edit(/features/*.feature)",
      "Edit(/store/test_*_characterization.py)",
      "Edit(/store/*.approved.txt)",
      "Edit(/verification/**)",
      "Edit(/.claude/**)"
    ]
  }
}
```

**Stage 2, after the step code and red run:** add these two lines to `deny`:

```json
      "Edit(/features/environment.py)",
      "Edit(/features/steps/**)",
```

Adjust the paths to the repo. Paths starting with `/` are relative to the project root. The rules block Claude Code's file edits, not shell commands, so check `git status` after every step.

## Glue prompt (step 3: write the step code)

```
Write the step definitions for <feature file>, so its scenarios run against the real app through <entry point, e.g. Django's test client>.

Rules:
- Do not edit the feature file, any characterization test, any approved file, or anything in verification/.
- Do not change application code. This step only adds test glue.
- You may add <step folder> and <environment file>. For steps that say "N minutes later", move the clock with <freezegun or equivalent>.
- Check behavior the way a user would: read results from what the user sees and what was saved. Do not call the code under change directly.

When done, run the scenarios and report which pass and which fail. Most should fail; that is expected. For each that passes, say why. Do not fix failures by changing the app. Do not commit anything.
```

## Change prompt (step 4: make the change, in a fresh session)

```
<One sentence: what the change does.> The rules are in <feature file> and <example map>.

Done means:
- The scenarios all pass.
- The characterization tests (<files>) change only where a rule in the example map explains the change.

Rules:
- Do not edit the feature file, the step code, any characterization test, any approved file, anything in verification/, or the existing tests. If an existing test fails, report which one and why.
- Never approve anything. Leave received files for me to review.
- <Any security rule the map implies, e.g. "Never take a price back from the submitted form.">
- Change nothing else: <list the behaviors that must stay>.
- If the rules don't settle a case, stop and ask me; don't decide it.

When done, run the scenarios, the characterization tests and the existing tests, and report the results. For each characterization line that differs from the approved file, name the rule that explains it. Also report any side effects you notice outside this change, and any behavior the rules don't cover. If you asked me questions, list each with my answer. Save the whole report to change-report.md in this folder as well as printing it. Do not commit anything.
```

Before each revision, remind the person to turn the plugin off again for the implementing session. To revise after review, describe what the business decided ("Rule 10 is new...", "Remove the second copy of the discount math"), repeat the rules in one line, and ask for the same report plus any lines that differ from the last report.
