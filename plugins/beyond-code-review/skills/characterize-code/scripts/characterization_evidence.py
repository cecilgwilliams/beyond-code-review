"""Write the evidence a person reviews before approving a characterization test.

Part of the beyond-code-review skill. Copy it into the repo (for example verification/scripts/)
so anyone can rerun the evidence. Needs: pytest, pytest-cov, radon, cosmic-ray (and behave for --with-behave).

Run from the repo root, inside the container, after running the characterization test
(so its .received.txt files exist):

    python verification/scripts/characterization_evidence.py store/views.py checkout \
        --before store/tests.py --after store/test_checkout_characterization.py

It works in a scratch copy of the repo, where the received files stand in as approved.
Your real approved files are never touched. It writes verification/evidence/<function>-characterization.md with:
  - the function's cyclomatic complexity
  - coverage of the function (lines and branches), existing tests vs. with the characterization test
  - mutation results (Cosmic Ray) for both, and every surviving mutant for you to judge
  - the received files and how many cases each holds

With --ticket PROJ-123, both file names start with PROJ-123-. --workers N sets the parallel mutation workers (default: half the CPUs, at most 4).

Your call on each surviving mutant goes in verification/evidence/<function>-triage.txt, one per line:
    342 ReplaceComparisonOperator_Eq_GtE | no difference | GET and POST behave the same
The report fills the "Your call" column from it, so your judgment survives a rerun.

Mutation takes a while (several seconds per mutant, run twice). Add --skip-before-mutation to
mutate only with the characterization test.
"""
import argparse
import ast
import datetime
import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from radon.complexity import cc_rank, cc_visit

SKIP = {'.git', '.venv', 'venv', 'verification', 'mutants', '__pycache__', '.approval_tests_temp', 'staticfiles'}
BIN = Path(sys.executable).parent


def sh(*cmd, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd).stdout.strip()


def pytest_cmd(tests):
    return [str(BIN / 'python'), '-m', 'pytest', '-x', '-q', '-p', 'no:cacheprovider',
            '-o', 'python_files=tests.py test_*.py', *tests]


def env():
    # Print approval failures as text. Otherwise ApprovalTests opens a diff tool for every failing run,
    # and mutation testing runs the tests hundreds of times.
    return dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
                APPROVAL_TESTS_USE_REPORTER='approvaltests.reporters.python_native_reporter.PythonNativeReporter')


def function_lines(source, function):
    """First line (including decorators) and last line of the function."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef) and node.name == function:
            first = min([d.lineno for d in node.decorator_list] + [node.lineno])
            return first, node.end_lineno
    sys.exit('No function named %s' % function)


def coverage_of(scratch, tests, target, function):
    package = Path(target).parts[0].removesuffix('.py')   # a top-level module or a package
    report = scratch / 'coverage.json'
    # without -x: stopping at a failing test would leave no coverage report
    command = [part for part in pytest_cmd(tests) if part != '-x']
    result = subprocess.run(command + ['--cov=' + package, '--cov-branch', '--cov-report=json:' + str(report),
                                                 '--cov-report='], cwd=scratch, capture_output=True, text=True, env=env())
    summary = (result.stdout.strip().splitlines() or [''])[-1]
    functions = json.loads(report.read_text())['files'][target]['functions']
    # coverage.py names methods Class.method
    data = next(v for k, v in functions.items() if k.split('.')[-1] == function)['summary']
    (scratch / '.coverage').unlink(missing_ok=True)
    return summary, data


def mutate(scratch, tests, target, first, last, with_behave=False, workers=0):
    """Run Cosmic Ray on the function's lines only. Returns (killed, total, survivors)."""
    command = shlex.join(pytest_cmd(tests))
    if with_behave:
        command = shlex.join(['bash', '-c', command + ' && ' + shlex.join(
            [str(BIN / 'behave'), '--format', 'null', '--no-summary', '--stop'])])
    config = scratch / 'cr.toml'
    config.write_text('[cosmic-ray]\nmodule-path = "%s"\ntimeout = 120.0\nexcluded-modules = []\n'
                      'test-command = "%s"\n\n[cosmic-ray.distributor]\nname = "local"\n'
                      % (target, command.replace('\\', '\\\\').replace('"', '\\"')))
    timed = time.time()   # one plain test run, to estimate the mutation time
    subprocess.run(['bash', '-c', command], cwd=scratch, capture_output=True, env=env())
    per_run = time.time() - timed
    baseline = subprocess.run([str(BIN / 'cosmic-ray'), 'baseline', str(config)], cwd=scratch,
                              capture_output=True, text=True, env=env())
    if baseline.returncode != 0:
        sys.exit('Cosmic Ray baseline failed: the tests do not pass on unmutated code, so every mutant would '
                 'look killed.\n' + (baseline.stdout + baseline.stderr)[-2000:])
    session = scratch / 'session.sqlite'
    session.unlink(missing_ok=True)
    subprocess.run([str(BIN / 'cosmic-ray'), 'init', str(config), str(session)], cwd=scratch, check=True,
                   capture_output=True, env=env())
    db = sqlite3.connect(session)
    outside = [r[0] for r in db.execute(
        'select job_id from mutation_specs where start_pos_row not between ? and ?', (first, last))]
    db.executemany('delete from mutation_specs where job_id = ?', [(j,) for j in outside])
    db.executemany('delete from work_items where job_id = ?', [(j,) for j in outside])
    db.commit()
    total = db.execute('select count(*) from work_items').fetchone()[0]
    db.close()
    # Cosmic Ray edits the module in place, so each worker gets its own copy of the repo and its own share of mutants.
    workers = workers or max(1, min(4, (os.cpu_count() or 2) // 2))
    estimate = per_run * total / workers
    print('  %d mutants, %d workers: about %s (one test run took %.1f s)' % (
        total, workers, ('%d min' % round(estimate / 60)) if estimate >= 90 else ('%d s' % max(1, round(estimate))), per_run), flush=True)
    running = []
    for n in range(workers):
        copy = scratch.parent / ('worker%d' % n)
        shutil.rmtree(copy, ignore_errors=True)
        shutil.copytree(scratch, copy)
        db = sqlite3.connect(copy / 'session.sqlite')
        jobs = [r[0] for r in db.execute('select job_id from mutation_specs order by job_id')]
        others = [(j,) for i, j in enumerate(jobs) if i % workers != n]
        db.executemany('delete from mutation_specs where job_id = ?', others)
        db.executemany('delete from work_items where job_id = ?', others)
        db.commit()
        db.close()
        running.append((copy, subprocess.Popen([str(BIN / 'cosmic-ray'), 'exec', 'cr.toml', 'session.sqlite'], cwd=copy,
                                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env())))
    started = time.time()
    while any(worker.poll() is None for _, worker in running):
        time.sleep(5)
        if time.time() - started >= 30 and int(time.time() - started) % 30 < 5:
            done = 0
            for copy, _ in running:
                try:
                    with sqlite3.connect(copy / 'session.sqlite') as progress:
                        done += progress.execute('select count(*) from work_results').fetchone()[0]
                except sqlite3.Error:
                    pass
            print('  %d/%d done, %d min so far' % (done, total, (time.time() - started) // 60), flush=True)
    codes = [worker.returncode for _, worker in running]
    if any(codes):
        sys.exit('Cosmic Ray stopped with an error (exit codes %s).' % codes)
    rows = []
    for copy, _ in running:
        db = sqlite3.connect(copy / 'session.sqlite')
        rows += db.execute('select m.start_pos_row, m.operator_name, r.test_outcome from mutation_specs m '
                           'join work_results r using (job_id)').fetchall()
        db.close()
    rows.sort(key=lambda r: r[:2])
    if len(rows) != total or any(r[2] is None for r in rows):
        sys.exit('Only %d of %d mutants have a result.' % (len(rows), total))
    print('  done in %d s with %d workers' % (time.time() - started, workers), flush=True)
    source_lines = (scratch / target).read_text().splitlines()
    survivors = [(row, op.replace('core/', ''), source_lines[row - 1].strip())
                 for row, op, outcome in rows if 'SURVIVED' in str(outcome).upper()]
    return total - len(survivors), total, survivors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('target', help='file holding the code under characterization')
    parser.add_argument('function')
    parser.add_argument('--before', nargs='+', required=True, help='tests that existed before this run')
    parser.add_argument('--after', nargs='+', required=True, help='the characterization tests')
    parser.add_argument('--skip-before-mutation', action='store_true')
    parser.add_argument('--workers', type=int, default=0, help='parallel mutation workers (default: half the CPUs, at most 4)')
    parser.add_argument('--ticket', default='', help='ticket ID to prefix the evidence file names with, e.g. PROJ-123')
    parser.add_argument('--with-behave', action='store_true',
                        help='also run behave in the mutation runs, so the spec counts as a check too')
    args = parser.parse_args()

    if sh('git', 'status', '--porcelain', '--', args.target):
        sys.exit('%s has uncommitted changes. Commit or undo them first.' % args.target)

    received = []
    for test in args.after:
        received += sorted(Path(test).parent.rglob(Path(test).stem + '.*.received.txt'))
    if not received:
        sys.exit('No received files. Run the characterization test first: pytest %s' % ' '.join(args.after))

    source = Path(args.target).read_text()
    first, last = function_lines(source, args.function)
    block = next(b for b in cc_visit(source) if b.name == args.function)

    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / 'repo'
        shutil.copytree('.', scratch, ignore=lambda d, names: [n for n in names if n in SKIP])
        for path in scratch.rglob('*'):   # approved files are often read-only; the scratch copy must be writable
            if path.is_file() and not path.is_symlink():
                path.chmod(path.stat().st_mode | 0o200)
        for f in received:   # the received files stand in as approved, only in the scratch copy
            shutil.copy(f, scratch / str(f).replace('.received.txt', '.approved.txt'))
            (scratch / f).unlink()

        print('Checking the test passes against its received files...', flush=True)
        check = subprocess.run(pytest_cmd(args.after), cwd=scratch, capture_output=True, text=True, env=env())
        if check.returncode != 0:
            sys.exit('The characterization test fails against its own received files. Run it twice in a row '
                     'to check that its output is stable.\n' + check.stdout[-2000:])

        print('Coverage...', flush=True)
        before_summary, before = coverage_of(scratch, args.before, args.target, args.function)
        after_summary, after = coverage_of(scratch, args.after, args.target, args.function)

        print('Mutation with the characterization test%s...' % (' and behave' if args.with_behave else ''), flush=True)
        after_mut = mutate(scratch, args.after, args.target, first, last, args.with_behave, args.workers)
        before_mut = None
        before_red = subprocess.run(pytest_cmd(args.before), cwd=scratch, capture_output=True, env=env()).returncode != 0
        if not args.skip_before_mutation and not before_red:
            print('Mutation with the existing tests...', flush=True)
            before_mut = mutate(scratch, args.before, args.target, first, last, workers=args.workers)

    def mut_cell(result):
        if result is None:
            return 'not run'
        killed, total, _ = result
        return '%d/%d (%d%%)' % (killed, total, round(100 * killed / total)) if total else '0 mutants'

    out_dir = Path('verification') / 'evidence'
    out_dir.mkdir(parents=True, exist_ok=True)
    triage = {}
    prefix = args.ticket + '-' if args.ticket else ''
    triage_file = out_dir / ('%s%s-triage.txt' % (prefix, args.function))
    if triage_file.exists():
        for entry in triage_file.read_text().splitlines():
            if entry.strip() and not entry.startswith('#'):
                key, call, why = [part.strip() for part in entry.split('|')]
                triage[key] = '%s: %s' % (call, why)
    survivors = after_mut[2] if after_mut else []
    judged = sum(1 for row, op, _ in survivors if triage.get('%d %s' % (row, op), '').startswith('no difference'))
    after_cell = mut_cell(after_mut)
    if survivors and judged == len(survivors):
        after_cell += '; %s judged no difference' % ('the survivor' if judged == 1 else 'all %d survivors' % judged)
    elif judged:
        after_cell += '; %d of %d survivors judged no difference' % (judged, len(survivors))
    lines = [
        '# Characterization of `%s` (evidence for approval)' % args.function,
        '',
        'Commit `%s` on branch `%s`, %s. Baseline: the received files, not yet approved.' % (
            sh('git', 'rev-parse', '--short', 'HEAD'), sh('git', 'branch', '--show-current'),
            datetime.datetime.now().strftime('%Y-%m-%d %H:%M')),
        '',
        '`%s` in `%s`, lines %d-%d. Cyclomatic complexity **%d** (rank %s).' % (
            args.function, args.target, first, last, block.complexity, cc_rank(block.complexity)),
        '',
        '| `%s` | Existing tests | With the characterization test%s |' % (
            args.function, ' (mutation also runs behave)' if args.with_behave else ''),
        '|---|---|---|',
        '| Tests | %s | %s |' % (before_summary, after_summary),
        '| Lines | %d/%d | %d/%d |' % (before['covered_lines'], before['num_statements'],
                                     after['covered_lines'], after['num_statements']),
        '| Branches | %d/%d | %d/%d |' % (before['covered_branches'], before['num_branches'],
                                        after['covered_branches'], after['num_branches']),
        '| Mutants killed | %s | %s |' % ('none: fails on unchanged code, so it cannot detect a change' if before_red else mut_cell(before_mut), after_cell),
        '',
        '## Surviving mutants: your call on each',
        '',
        'Each survivor is a change to `%s` that the characterization test did not notice. '
        'Mark it **gap** (add a case before approving) or **no difference** (the change '
        'cannot be seen from outside, so there is nothing to test).' % args.function,
        '',
        '| Line | Mutation | Code | Your call |',
        '|---|---|---|---|',
    ]
    rows = []
    for row, op, code in after_mut[2]:
        rows.append('| %d | %s | `%s` | %s |' % (row, op, code, triage.get('%d %s' % (row, op), '')))
    lines += rows or ['| | none | | |']
    untriaged = sum(1 for r in rows if r.endswith('|  |'))
    if untriaged:
        lines += ['', '**%d survivor(s) still need your call** (add them to `%s`).' % (untriaged, triage_file)]
    lines += ['', '## Received files', '']
    for f in received:
        lines.append('- `%s`: %d cases' % (f, len([l for l in f.read_text().splitlines() if l.strip()])))
    lines += ['', 'Mutation cannot see a removed call or a changed default. For those, check that each '
              'effect of `%s` (what it returns, saves, changes or redirects to) appears in the received '
              'files.' % args.function]

    report = out_dir / ('%s%s-characterization.md' % (prefix, args.function))
    report.write_text('\n'.join(lines) + '\n')
    print('Wrote %s' % report)


if __name__ == '__main__':
    main()
