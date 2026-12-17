#!/usr/bin/env python3
"""Does a Min message read an argument that Max may not have sent? (check_argc.py knows only plain Max handlers.)

Usage:  check_min_args.py FOLDER...      exit status 1 if there is one
        check_min_args.py --self-test

message<>s are registered with A_GIMME: the user can send them without a value, args is then empty and args[0] is read
past its end (a crash). Found 2026-12-17: tap.counter~ "set" and tap.elixir~ "gtime"; their originals were registered
with A_LONG / A_FLOAT, so Max refused them without a number. Reported: a message that reads args[N] and never looks at
args.size(), args.empty(), args.begin() nor calls require(args, ...). int, float and number always come with a value,
so there only args[0] is fine. Attributes are not looked at: the Min-API itself hands them their value.
"""
import os
import re
import sys

MESSAGE = re.compile(r'\bmessage<[^;{}()"]*>\s+\w+\s*\{\s*this\s*,\s*"([^"]+)"')
READ = re.compile(r'\bargs\s*\[\s*(\w+)\s*\]')
TESTED = re.compile(r'\bargs\s*\.\s*(?:size|empty|begin)\b|\brequire\s*\(\s*args\b')
ALWAYS_ONE = {'int', 'float', 'number'}
# Sent by Max or the Min-API itself, always with their values (the user cannot send them)
INTERNAL = {'maxclass_setup', 'jitclass_setup', 'dspsetup', 'setup', 'dspstate', 'notify', 'fileusage', 'savestate', 'patchlineupdate', 'paint', 'oksize',
            'mouseenter', 'mouseleave', 'mousedown', 'mouseup', 'mousemove', 'mousedrag', 'mousedragdelta', 'mousedoubleclick', 'mousewheel'}


def strip(text):
    """Comments to spaces, same length and lines (strings stay: the message's name is one)."""
    return re.sub(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?\*/',
                  lambda m: m.group(0) if m.group(0)[0] == '"' else re.sub(r'[^\n]', ' ', m.group(0)), text, flags=re.S)


def body(text, start):
    """From the first { after start to the } that closes it; brackets in strings do not count."""
    flat = re.sub(r'"(?:\\.|[^"\\\n])*"', lambda m: ' ' * len(m.group(0)), text)
    i, depth = flat.index('{', start), 0
    for j in range(i, len(flat)):
        depth += (flat[j] == '{') - (flat[j] == '}')
        if not depth:
            return text[i:j]
    return text[i:]


def check(text):
    text, found, n = strip(text), [], 0
    for m in MESSAGE.finditer(text):
        n += 1
        b = body(text, m.start())
        reads = [r for r in READ.findall(b) if not (m[1] in ALWAYS_ONE and r == '0')]
        if reads and m[1] not in INTERNAL and not TESTED.search(b):
            found.append((text.count('\n', 0, m.start()) + 1, m[1], reads[0]))
    return n, found


def self_test():
    one = 'message<> a { this, "%s", "text }", MIN_FUNCTION { %s return {}; } };'
    cases = [(one % ('set', 'x = args[0];'), 1), (one % ('set', 'if (args.empty()) { return {}; } x = args[0];'), 0),
             (one % ('int', 'x = args[0];'), 0), (one % ('int', 'x = args[1];'), 1), (one % ('make', 'if (require(args, 1, "make")) x = args[0];'), 0),
             (one % ('bang', 'x = 1; // args[0]'), 0), (one % ('maxclass_setup', 'x = args[0];'), 0), ('message<threadsafe::yes> ' + (one % ('set', 'x = args[0];'))[10:], 1)]
    bad = [c for c, want in cases if check(c)[0] != 1 or len(check(c)[1]) != want]
    print('self-test: ' + ('ok' if not bad else 'FAILED %r' % bad))
    return 1 if bad else 0


def main(argv):
    if argv == ['--self-test']:
        return self_test()
    if not argv or any(a.startswith('-') or not os.path.isdir(a) for a in argv):
        print(__doc__)
        return 2
    messages = bad = 0
    for top in argv:
        for d, _, fs in sorted(os.walk(top)):
            for f in sorted(fs):
                if f.endswith(('.cpp', '.h')) and not f.endswith('_test.cpp'):
                    with open(os.path.join(d, f), encoding='utf-8') as h:
                        n, found = check(h.read())
                    messages += n
                    bad += len(found)
                    for line, name, read in found:
                        print('%s:%d: message "%s" reads args[%s] without looking whether it was sent' % (os.path.join(d, f), line, name, read))
    print('%d messages, %d findings' % (messages, bad))
    return 1 if bad or not messages else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
