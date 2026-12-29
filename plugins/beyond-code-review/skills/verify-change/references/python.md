# Python reference for verifying a change

## Contents
1. Run the checks
2. Compare received with approved files
3. Mutation on the changed code
4. Carry triage forward
5. Run summary template

## 1. Run the checks

```
export APPROVAL_TESTS_USE_REPORTER=approvaltests.reporters.python_native_reporter.PythonNativeReporter
git status && git diff --stat
behave
python manage.py test
pytest store/test_*_characterization.py
```
Expect: no diff tool windows; every scenario passes; the existing tests pass (or use the repo's own test command); the characterization tests fail only where behavior changed, leaving `.received.txt` files.

## 2. Compare received with approved files

A short script beats reading by eye. Match field names exactly: `total=` also appears inside `subtotal=`, so anchor the name.

```python
import re

def field(line, name):
    m = re.search(r"(?<![a-z_])" + name + r"=(\{[^}]*\}|\[[^\]]*\]|\S+)", line)
    return m.group(1) if m else None

FIELDS_A_RULE_MAY_CHANGE = ['shown', 'discount', 'fee', 'total', 'codes', 'uses']   # adjust per change

for name in ['store/test_checkout_characterization.test_money']:
    approved = open(name + '.approved.txt').read().splitlines()
    received = open(name + '.received.txt').read().splitlines()
    assert len(approved) == len(received), 'case count changed'
    for n, (a, r) in enumerate(zip(approved, received), 1):
        if a == r:
            continue
        changed = [f for f in FIELDS_A_RULE_MAY_CHANGE if field(a, f) != field(r, f)]
        strip = lambda s: re.sub(r"(?<![a-z_])(%s)=(\{[^}]*\}|\[[^\]]*\]|\S+)" % '|'.join(FIELDS_A_RULE_MAY_CHANGE), '', s)
        other = '  <-- OTHER FIELDS CHANGED' if strip(a) != strip(r) else ''
        print(n, a.split(' =>')[0], '|', ', '.join('%s %s->%s' % (f, field(a, f), field(r, f)) for f in changed), other)
```

Also check an invariant across every received line, for example:
```python
mismatches = [n for n, r in enumerate(received, 1) if field(r, 'shown') != field(r, 'total')]
```

## 3. Mutation on the changed code

The person commits the code first; the evidence script refuses a target with uncommitted changes, so each report names the commit it measured.

```
python verification/scripts/characterization_evidence.py store/views.py checkout \
    --before store/tests.py --after store/test_checkout_characterization.py --with-behave
```

- `--with-behave` makes Cosmic Ray's test command `bash -c "pytest ... && behave --format null --stop"`, so the spec counts as a check.
- The script runs `cosmic-ray baseline` first and stops if the tests fail on unchanged code. That stopped a run once where an out-of-date step file made behave fail, which would otherwise have reported every mutant killed.
- Received files are the baseline, so run it before approving.
- Timing on a laptop: about 3–4 minutes with the characterization tests plus behave, and 7–13 minutes for the existing-tests column, for 100–300 mutants.

Cosmic Ray splits its test command with shlex. Quote options that contain spaces, or pytest may collect nothing and every mutant will look killed.

Common "no difference" survivors in Django views:
- `request.method == 'POST'` → `>= 'POST'`
- `< now()` → `<= now()`
- `if created:` that only controls a log line
- `amount > 0` → `!= 0` when the amount can never be negative

## 4. Carry triage forward

The triage file (`verification/evidence/<function>-triage.txt`) keys calls by line number and operator. After the change, the line numbers shift:
1. Run the evidence once. Survivors show up with an empty "Your call."
2. For survivors that are the same change at a new line (same code, same operator), carry the earlier call forward.
3. Update the header with the new commit; the old calls stay in git history.
4. Rerun so the report shows the calls.

```
# Line numbers are for store/views.py after the change (commit <hash>).
# Calls before the change are in git history (commit <hash>).
349 ReplaceComparisonOperator_Eq_GtE | no difference | GET and POST behave the same either way
```

## 5. Run summary template

```markdown
# <change>: verification summary

Ticket: <ID, if there is one>

| | Before | After |
|---|---|---|
| <invariant, e.g. orders charged a different amount than shown> | 32 of 78 | 0 |
| Scenarios passing | 2 of 11 (red run) | 16 of 16 |
| <function> mutants killed | 26% (existing tests) | 97% (characterization + spec) |

## Business questions decided
| # | Question | Raised by | Answer |
|---|---|---|---|

## What the checks caught
- <findings from review, the agent's questions, mutation>

## Follow-ups
- <side effects and out-of-scope items>
```
