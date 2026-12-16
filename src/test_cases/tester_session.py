"""Tester input for manual execution (0100 §7, §9.1, §10.3, §12.2).

The framework gives a recommendation (test_result); the tester confirms the
preconditions, records observations and decides the final result. Each
function takes an `ask` callable (default: console) so a future test suite can
reuse the context for several test cases and tests can script the answers.
"""
import json
from pathlib import Path

# (field, required); a test suite can supply them once via a context file.
CONTEXT_FIELDS = (('test_run_id', True), ('vehicle', True), ('sw_version', True), ('tester', False))
FINAL_RESULTS = ('PASS', 'FAIL', 'BLOCKED', 'INCONCLUSIVE')


def console(prompt):
    """Default `ask`: resolves input() at call time, so it can be replaced."""
    return input(prompt)


def load_context(path):
    """Read test context (test_run_id, vehicle, sw_version, tester) from JSON."""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    known = {name for name, _ in CONTEXT_FIELDS}
    if not isinstance(data, dict) or set(data) - known:
        raise ValueError(f'Context file may only contain: {", ".join(sorted(known))}')
    if not all(isinstance(v, str) for v in data.values()):
        raise ValueError('Context values must be strings')
    return data


def collect_context(given, ask=console):
    """Complete the test context; asks only for fields not given.

    given: values from the command line or a context file. A required field
    is asked until it is not empty; an optional one may be left empty.
    """
    context = {k: v.strip() for k, v in given.items() if v and v.strip()}
    for name, required in CONTEXT_FIELDS:
        while name not in context:
            value = ask(f'{name}{"" if required else " (optional)"}: ').strip()
            if value:
                context[name] = value
            elif not required:
                break
    return context


def confirm_preconditions(preconditions, ask=console):
    """Ask the tester to confirm each precondition of the test case (y/n)."""
    confirmed = []
    for text in preconditions:
        answer = ''
        while answer not in ('y', 'n'):
            answer = ask(f'Precondition fulfilled? {text} [y/n]: ').strip().lower()
        confirmed.append({'text': text, 'confirmed': answer == 'y'})
    return confirmed


def ask_comment(ask, required):
    while True:
        comment = ask('Tester comment' + (' (required): ' if required else ' (optional): ')).strip()
        if comment or not required:
            return comment


def collect_assessment(recommendation, ask=console):
    """Manual observations, final result and comment of the tester.

    The final result may differ from the framework recommendation, but then
    a comment is required (0100 §12.2).
    """
    observations = []
    while True:
        line = ask('Manual observation (ENTER to finish): ').strip()
        if not line:
            break
        observations.append(line)
    final = ''
    while final not in FINAL_RESULTS:
        final = ask(f'Final result [{"/".join(FINAL_RESULTS)}] (recommendation: {recommendation}): ').strip().upper()
    assessment = {'manual_observations': observations, 'final_result': final}
    comment = ask_comment(ask, required=final != recommendation)
    if comment:
        assessment['tester_comment'] = comment
    return assessment
