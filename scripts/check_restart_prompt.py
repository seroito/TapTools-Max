#!/usr/bin/env python3
"""Check notes/restart-prompt.md, the prompt that starts the next session after a reboot.

Usage:  check_restart_prompt.py [FILE]
        check_restart_prompt.py --staged     the version git would commit (CI checks the committed file, not the local one)
        check_restart_prompt.py --self-test

FILE defaults to notes/restart-prompt.md of this repository. Taken over from LitterPower (there from the
Jamoma057 fork), 2026-12-17.

Reported (exit status 1):
- the "State now" block (between "<!-- STATE NOW" and "<!-- /STATE NOW -->") is missing, appears twice, has no
  "State now (YYYY-MM-DD)" line or more than MAX_STATE_LINES lines: the current state belongs in this one short
  place, history goes to REVIVAL.md section 10;
- a named file in scripts/ or notes/ that does not exist, or a named Python script that does not compile;
- a local absolute path (/home/, /media/, /mnt/, a drive letter): only the placeholders <DATA>, <WINDOWS>,
  <user> belong here (no private data in the repository).
- "prepare for restart" named without saying that the prompt goes into the reply text (here and in the
  repository's CLAUDE.md): tool output (cat, Read) is not shown to the user, who missed the prompt twice (2026-12-22).
--self-test runs the check on broken examples and fails if any of them passes (the counter-test, also in CI).
"""
import os
import re
import sys
import tempfile

MAX_STATE_LINES = 12
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = '<!-- STATE NOW', '<!-- /STATE NOW -->'
REPLY = re.compile(r'reply\s+text', re.I)
LOCAL_PATH = re.compile(r'(?<![\w<])(/home/|/media/|/mnt/|/Users/(?!<user>)|\b[A-Za-z]:[\\/])')


def check(text, repo=REPO):
    problems = []
    starts, ends = text.count(START), text.count(END)
    if starts != 1 or ends != 1:
        problems.append(f'"State now" block: {starts} start and {ends} end markers (want 1 each)')
    else:
        a = text.index(START)
        b = text.index(END)
        block = text[text.index('-->', a) + 3:b] if b > a else ''
        lines = [l for l in block.splitlines() if l.strip()]
        if not re.search(r'^State now \(\d{4}-\d{2}-\d{2}\):', block, re.M):
            problems.append('"State now" block: no line "State now (YYYY-MM-DD):"')
        if len(lines) > MAX_STATE_LINES:
            problems.append(f'"State now" block: {len(lines)} lines (at most {MAX_STATE_LINES}; history goes to '
                            'REVIVAL.md section 10)')
    seen = set()
    for m in re.finditer(r'(?<![\w/.-])((?:scripts|notes)/(?:[\w-]+/)*)?([\w.-]+\.(?:py|sh|md|cmake))\b', text):
        prefix, name = m.group(1) or '', m.group(2)
        if (prefix, name) in seen:
            continue
        seen.add((prefix, name))
        where = [prefix] if prefix else ['', 'notes', 'scripts']
        path = next((p for p in (os.path.join(repo, w, name) for w in where) if os.path.isfile(p)), None)
        if path is None:
            problems.append(f'{prefix}{name}: not found')
        elif name.endswith('.py'):
            try:
                with open(path, 'rb') as f:
                    compile(f.read(), path, 'exec')
            except (SyntaxError, ValueError) as e:
                problems.append(f'{prefix}{name}: does not compile: {e}')
    if 'prepare for restart' in text and not REPLY.search(text):
        problems.append('"prepare for restart" without "reply text": the prompt must be put into the reply itself, '
                        'tool output is not shown to the user')
    claude = os.path.join(repo, 'CLAUDE.md')
    if os.path.isfile(claude):
        with open(claude, encoding='utf-8') as f:
            c = f.read()
        if 'restart-prompt.md' in c and not REPLY.search(c):
            problems.append('CLAUDE.md: the restart steps do not say that the prompt goes into the reply text')
    for n, line in enumerate(text.splitlines(), 1):
        if LOCAL_PATH.search(line):
            problems.append(f'line {n}: local absolute path (use <DATA>, <WINDOWS>, <user>): {line.strip()[:80]}')
    return problems


def self_test():
    good = (f'x\n{START} note -->\nState now (2026-12-11):\n- Waiting for: test.\n{END}\n'
            'Run `scripts/run_checks.py` and read CLAUDE.md.\n'
            'On "prepare for restart" put this prompt into your reply text.\n')
    bad = {
        'no block': good.replace(START, '<!-- other').replace(END, ''),
        'two blocks': good + f'{START} -->\nState now (2026-12-12):\n{END}\n',
        'no date line': good.replace('State now (2026-12-11):', 'State:'),
        'too long': good.replace('- Waiting for: test.', '\n'.join(f'- line {i}' for i in range(MAX_STATE_LINES + 1))),
        'missing script': good + 'Then `scripts/no_such_tool.py`.\n',
        'missing note': good + 'See notes/no-such-note.md.\n',
        'local path': good + 'Open /media/someone/disk/x.\n',
        'drive letter': good + 'Open D:\\DEV\\x.\n',
        'printed by a tool only': good.replace('put this prompt into your reply text', 'print this prompt'),
    }
    failed = 0
    if check(good):
        failed += 1
        print('self-test: the good example fails:', check(good))
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, 'scripts'))
        with open(os.path.join(tmp, 'scripts', 'broken.py'), 'w') as f:
            f.write('def x(:\n')
        if not check('`scripts/broken.py`', repo=tmp):
            failed += 1
            print('self-test: a script that does not compile passes')
        with open(os.path.join(tmp, 'CLAUDE.md'), 'w') as f:
            f.write('6. Print the content of `notes/restart-prompt.md`, ready to paste.\n')
        if not any(p.startswith('CLAUDE.md') for p in check(good, repo=tmp)):
            failed += 1
            print('self-test: a CLAUDE.md that only prints the prompt passes')
    for name, text in bad.items():
        if not check(text):
            failed += 1
            print(f'self-test: "{name}" passes')
    print(f'self-test: {len(bad) + 3} examples, {failed} wrong')
    return 1 if failed else 0


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    if argv == ['--staged']:
        import subprocess
        r = subprocess.run(['git', '-C', REPO, 'show', ':notes/restart-prompt.md'], capture_output=True, text=True, encoding='utf-8')
        if r.returncode:
            print(r.stderr.strip())
            return 2
        problems = check(r.stdout)
        for p in problems:
            print(f'notes/restart-prompt.md (staged): {p}')
        print(f'{len(problems)} problems')
        return 1 if problems else 0
    if len(argv) > 1 or any(a.startswith('-') for a in argv):
        print(__doc__)
        return 2
    path = argv[0] if argv else os.path.join(REPO, 'notes', 'restart-prompt.md')
    if not os.path.isfile(path):
        print(__doc__)
        return 2
    with open(path, encoding='utf-8') as f:
        problems = check(f.read())
    for p in problems:
        print(f'{path}: {p}')
    print(f'{len(problems)} problems')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
