# Triage file

Save one per characterized function, for example `verification/evidence/<function>-triage.txt`. One line per surviving mutant: the line number and the mutation operator (as the mutation tool names them), the call, and why.

```
# Your call on each surviving mutant:  line operator | gap or no difference | why
# Line numbers are for store/views.py at commit <hash>.
342 ReplaceComparisonOperator_Eq_GtE | no difference | 'GET' >= 'POST' is false, so it behaves like == for GET and POST
358 ReplaceComparisonOperator_Lt_LtE | no difference | a request can't land on exactly now
371 ReplaceComparisonOperator_LtE_Eq | gap, closed | stock can go negative today (plain IntegerField); case "stock below zero" added
442 AddNot | no difference | only changes a log line
```

Calls:
- **no difference:** nothing outside the function can observe the change
- **gap, closed:** a case was added, and the mutant is now killed (kept as a record)
- **question:** waiting on the person; the person's answer becomes "no difference" or "gap"

The person owns this file. Suggest calls, but don't write a final call the person hasn't agreed to.

When the code changes, line numbers shift. Carry each call forward to the new line and update the commit in the header. The old calls stay in git history.
