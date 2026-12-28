# Python reference: behave and freezegun

What worked on a real Django app.

Install the test tools in the same pip command as the repo's requirements, so pip picks versions that fit the repo's pinned framework:
```
pip install -r requirements.txt behave freezegun
```

## 1. behave with Django (without behave_django)

Setting up Django in `features/environment.py` avoids adding a test-only app to `INSTALLED_APPS`, which would break installs from a `requirements.txt` that doesn't list it:

```python
import os, sys
from pathlib import Path
import django

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings')
django.setup()   # at import time, before the steps import models

from django.db import transaction
from django.test import Client
from django.test.runner import DiscoverRunner

def before_all(context):
    context.runner = DiscoverRunner(verbosity=0, interactive=False)
    context.runner.setup_test_environment()
    context.old_db = context.runner.setup_databases()

def after_all(context):
    context.runner.teardown_databases(context.old_db)
    context.runner.teardown_test_environment()

def before_scenario(context, scenario):
    context.atomic = transaction.atomic()
    context.atomic.__enter__()
    context.client = Client()

def after_scenario(context, scenario):
    transaction.set_rollback(True)
    context.atomic.__exit__(None, None, None)
```

Steps should read what a user sees (parse the rendered HTML for a total) and what was saved (query the model), and go through real URLs. If a form refuses an input the scenario needs (an expired code), recreate how it would really happen: make it valid, enter it, then make it invalid again.

## 2. Moving the clock

For rules about time ("what the customer saw holds for 30 minutes"), use freezegun in the step code; the app needs no change:

```python
from freezegun import freeze_time

@when('I place the order {minutes:d} minutes later')
def step_impl(context, minutes):
    with freeze_time(datetime.datetime.now() + datetime.timedelta(minutes=minutes)):
        place_order(context)
```

Test both sides of the limit (29 and 31 minutes), and the case that could extend it (a failed attempt in between).

## 3. Saving the red run

```
behave -f plain -o verification/evidence/<change>-red-run.txt
```
`-f plain` lists each scenario and step with its result. behave prints the pass/fail summary to the terminal, so note those numbers in the commit message.
