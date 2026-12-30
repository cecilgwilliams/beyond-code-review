# Python and Django reference

What worked on a real Django app (an online store's checkout with discount codes), and the pitfalls hit along the way.

## Contents
1. Install
2. Characterization tests with ApprovalTests and pytest-django
3. The evidence script
4. Mutation testing with Cosmic Ray
5. Pitfalls

## 1. Install

Check first, in the project's environment (its virtual environment, not the system Python):
```
python -m pip show approvaltests pytest pytest-cov radon cosmic-ray behave
```
List what's missing, ask the person, and install only into that environment. Offer to add them to the project's dev dependencies (`requirements-dev.txt`, `pyproject.toml` or whatever the project uses).


Install the repo's requirements and the test tools **in one pip command**, so pip picks tool versions that fit the repo's pinned framework. Installing them separately once pulled behave-django 2.0 (needs Django 5.2) on top of a repo pinned to Django 4.2.

```
pip install -r requirements.txt approvaltests pytest pytest-django pytest-cov radon cosmic-ray
```

Ignore ApprovalTests' temp folder and coverage data locally:
```
echo ".approval_tests_temp/" >> .git/info/exclude
echo ".coverage" >> .git/info/exclude
```

## 2. Characterization tests with ApprovalTests and pytest-django

**Use plain pytest functions with pytest-django's `db` fixture, not Django's `TestCase`.** ApprovalTests (21.x) names the approved file after the outermost test frame, and Django's `TestCase` adds its own `_setup_and_call` frame, so the file gets named after Django and lands in Django's folder.

Skeleton (a checkout view; adapt the names):

```python
import pytest
from approvaltests.combination_approvals import verify_all_combinations
from django.contrib.messages import get_messages
from django.db import transaction
from django.test import Client
from django.urls import reverse

CARTS = {                                   # labels -> inputs, so the approved file reads well
    'mug x1 = $2.00': {'mug': 1},
    'pen x6 + mug x3 = $15.00': {'pen': 6, 'mug': 3},   # exactly on the free-delivery line
}
CODES = [[], ['WELCOME10'], ['FIVEOFF'], ['EXPIRED'], ['NOPE', 'WELCOME10']]   # include order-dependent cases


@pytest.fixture
def store(db):
    ...  # create a user, products and codes; return what the cases need


def checkout(store, cart, codes=(), **form):
    """One case in a savepoint that is rolled back, so all cases share one database."""
    with transaction.atomic():
        client = Client()
        client.force_login(store.user)        # skips password hashing; fast
        session = client.session              # set state directly, to test this view alone
        session['cart'] = {...}
        session.save()
        response = client.post(reverse('checkout'), form)
        result = describe(response)
        transaction.set_rollback(True)
    return result


def describe(response):
    """Read back every effect. Never calculate an expected value here."""
    # status and redirect target (by URL name), messages, the saved order's fields,
    # stock after, use counts before -> after, whether the cart was emptied, what the page showed
    ...


def test_money(store):
    verify_all_combinations(lambda cart, codes: checkout(store, CARTS[cart], codes),
                            [list(CARTS), CODES])
```

Useful details:
- **Effects worth recording:** created rows (find new ones by remembering the ids that existed before the request), counters as `before->after`, `resolve(response.url).url_name` for redirects, `get_messages(response.wsgi_request)`, whether a session key is still present, and values the page showed (from `response.context` or the HTML).
- **Times:** build inputs relative to `datetime.now()` and describe outputs ("on a quarter hour, 45–60 min ahead"), never print them.
- **Empty approved files:** ApprovalTests creates an empty `.approved.txt` on the first failing run. Approving means overwriting it with the received file.

## 3. The evidence script

**Before giving the person any test command,** have them turn off ApprovalTests' diff tool in that terminal. Otherwise every failing approval test opens a window, and a mutation run opens hundreds:
```
export APPROVAL_TESTS_USE_REPORTER=approvaltests.reporters.python_native_reporter.PythonNativeReporter
```

`scripts/characterization_evidence.py` (copy it into the repo, for example `verification/scripts/`). From the repo root, after running the characterization test so its `.received.txt` files exist:

```
python verification/scripts/characterization_evidence.py store/views.py checkout \
    --before store/tests.py --after store/test_checkout_characterization.py [--with-behave] [--skip-before-mutation] [--ticket PROJ-123] [--workers 2]
```

What it does:
- refuses to run if the target file has uncommitted changes, so each report names the exact commit measured
- copies the repo to a scratch folder and treats the received files as approved there, so the evidence exists **before** approval and the real approved files are never touched
- reports cyclomatic complexity (radon) for the function
- reports coverage of the function (lines and branches, from coverage.py's per-function data) for the existing tests and for the characterization tests
- runs Cosmic Ray mutation, filtered to the function's lines (decorators included), for both, after a baseline check
- lists every surviving mutant, filling the "Your call" column from `verification/evidence/<function>-triage.txt`
- writes `verification/evidence/<function>-characterization.md`
- `--ticket PROJ-123` starts the report and triage file names with the ticket ID
- `--workers N` sets the parallel mutation workers (default: half the CPUs, at most 4); after a single timed test run it prints an estimate of how long mutation will take
- works with read-only approved files (the scratch copy is made writable)
- when survivors are judged "no difference" in the triage file, the report's kill-rate cell says so, so a low percentage isn't misread
- `--with-behave` adds `behave` to the mutation runs, so a spec counts as a check too (verify-change uses it after the change)
- works with a top-level module (`gilded_rose.py`) or a package, with methods (`Class.method` in coverage data), and with approved files in a subfolder (an `approvaltests_config.json` setting)
- reports "none" for the existing tests' mutation when they already fail on unchanged code, since they can't detect a change
- runs mutation in up to 4 parallel workers, each with its own copy of the repo, and checks every mutant got a result
- sets `APPROVAL_TESTS_USE_REPORTER` to the text reporter for its own runs, so no diff tool opens

Timing on a laptop, before parallel workers: about 3–4 minutes of mutation with the characterization tests and 7–13 minutes with a typical existing suite, for a function of 100–300 mutants, mostly pytest and Django start-up per mutant. A small module without Django took 11 seconds with 4 workers. It prints progress every 30 seconds.

Triage file format, one line per survivor:
```
365 ReplaceComparisonOperator_Lt_LtE | no difference | a request can't land on exactly now
```
When the code changes, line numbers shift. Carry the calls forward to the new lines and note in a comment which commit they apply to.

## 4. Mutation testing with Cosmic Ray

- **mutmut 3 skips decorated functions,** and most Django views are decorated (`@login_required`), so it mutated nothing in the view. Cosmic Ray mutates the file in place and works with decorators.
- Cosmic Ray mutates the whole module. Filter its session database to the function's line range after `cosmic-ray init` (delete rows from `mutation_specs` and `work_items` outside the range). The script does this.
- **Cosmic Ray splits `test-command` with shlex.** An unquoted option containing a space (`-o python_files=tests.py test_*.py`) was split in two, pytest collected nothing, and every mutant looked killed: 301/301 in 90 seconds. Quote such options, and run `cosmic-ray baseline` first; it fails if the tests don't pass on unchanged code.

Common "no difference" survivors in Django views:
- `request.method == 'POST'` → `>= 'POST'` (`'GET' >= 'POST'` is false, so it behaves like `==`)
- `< now()` → `<= now()` (a request can't land on exactly now)
- a condition that only controls a log line

## 5. Pitfalls

- **Float money.** `int(total * 100) / 100` can lose a cent ($2.89 became $2.88). Quantize with `Decimal(str(round(x, 6)))` and `ROUND_DOWN` (or the rounding the business chose).
- **Stale files fool checks.** A stale approved file makes a test fail no matter what, so every mutant looks caught. Rerun on the real repo before trusting a hand check.
- **Shell history.** Rerunning the wrong evidence command is easy; check the report's function name and commit.
- **Received files already renamed.** The script needs the received files. If they were approved too early, rename them back to `.received.txt` and rerun.
- **A repo `.venv` made on a Mac won't run in a Linux container.** Keep the container's environment elsewhere (for example a Docker volume).
