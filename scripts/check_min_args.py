#!/usr/bin/env python3
"""Faults of objects made with the Min-API: a message that reads an argument that Max may not have sent (check_argc.py
knows only plain Max handlers), and a timer that is not stopped when the object goes.

Usage:  check_min_args.py FOLDER...      exit status 1 if there is one
        check_min_args.py --self-test

message<>s are registered with A_GIMME: the user can send them without a value, args is then empty and args[0] is read
past its end (a crash). Found 2026-12-17: tap.counter~ "set" and tap.elixir~ "gtime"; their originals were registered
with A_LONG / A_FLOAT, so Max refused them without a number. Reported: a message that reads args[N] and never looks at
args.size(), args.empty(), args.begin() nor calls require(args, ...). int, float and number always come with a value,
so there only args[0] is fine. Attributes are not looked at: the Min-API itself hands them their value.

timer<>: when an object goes, the Min-API frees what the timer calls before the timer itself, so one that fires just then
uses freed memory. Reported: a timer<> member that the destructor does not stop(). Found 2026-12-17 with AddressSanitizer
(tap.bloom, tap.gardener, tap.tune~; four more objects of TapTools and Jamoma's j.ui had the same gap).

attribute<> setters run while the object is being built (the Min-API hands each one its default), and C++ builds the
members in the order they are declared: a setter that uses a member declared further down uses one that is not there yet.
Found 2026-12-22: tap.convolve~'s "normalize" setter called m_rebuild.set() on a queue<> declared 130 lines later, and every
new tap.convolve~ crashed Max 9 in qelem_set (the test stand-in's qelem_set does nothing). Reported: a member used in an
attribute<>'s braces that is declared after that attribute.
"""
import os
import re
import sys

MESSAGE = re.compile(r'\bmessage<[^;{}()"]*>\s+\w+\s*\{\s*this\s*,\s*"([^"]+)"')
TIMER = re.compile(r'\btimer<[^;{}()"]*>\s+(\w+)\s*\{')
DESTRUCTOR = re.compile(r'(?<![\w:.>])~\w+\s*\(\s*\)[^;{}]*\{|::~\w+\s*\(\s*\)[^;{}]*\{')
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


def timers(text):
    """(line, name) of the timers that no destructor stops."""
    text = strip(text)
    ends = ' '.join(body(text, m.start()) for m in DESTRUCTOR.finditer(text))
    return [(text.count('\n', 0, m.start()) + 1, m[1]) for m in TIMER.finditer(text) if not re.search(r'\b%s\s*\.\s*stop\s*\(' % m[1], ends)]


ATTRIBUTE = re.compile(r'\battribute<[^;{}()"]*>\s+(\w+)\s*\{')
MEMBER = re.compile(r'^    (?:static\s+|const\s+|mutable\s+|inline\s+|constexpr\s+)*[\w:]+(?:<[^;{}()]*>)?[\s*&]+(\w+)\s*(?:\{|=(?!=)|;|\[)', re.M)


def early(text):
    """(line, attribute, member): an attribute<>'s braces use a member declared after the attribute."""
    text, found = strip(text), []
    members = {}
    for m in MEMBER.finditer(text):
        if not re.match(r'\s*(?:static|constexpr)\b', m[0]):     # constants exist before any object
            members.setdefault(m[1], m.start())
    for m in ATTRIBUTE.finditer(text):
        b = body(text, m.start())
        end = m.start() + len(b)
        code = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', b)      # names in descriptions do not count
        for name in sorted(set(re.findall(r'\b(\w+)\b', code))):
            if members.get(name, -1) > end:
                found.append((text.count('\n', 0, m.start()) + 1, m[1], name))
    return found


def self_test():
    one = 'message<> a { this, "%s", "text }", MIN_FUNCTION { %s return {}; } };'
    cases = [(one % ('set', 'x = args[0];'), 1), (one % ('set', 'if (args.empty()) { return {}; } x = args[0];'), 0),
             (one % ('int', 'x = args[0];'), 0), (one % ('int', 'x = args[1];'), 1), (one % ('make', 'if (require(args, 1, "make")) x = args[0];'), 0),
             (one % ('bang', 'x = 1; // args[0]'), 0), (one % ('maxclass_setup', 'x = args[0];'), 0), ('message<threadsafe::yes> ' + (one % ('set', 'x = args[0];'))[10:], 1)]
    bad = [c for c, want in cases if check(c)[0] != 1 or len(check(c)[1]) != want]
    clock = 'timer<> m_a{this, MIN_FUNCTION{ m_a.stop(); return {}; }}; timer<timer_options::defer_delivery> b_ {this, f};'
    bad += [c for c, want in [(clock, ['m_a', 'b_']), (clock + ' ~x() { m_a.stop(); }', ['b_']), (clock + ' // ~x() { m_a.stop(); }', ['m_a', 'b_']),
                              (clock + ' ~x() override { for (;;) { y(); } m_a.stop(); b_.stop(); }', [])] if [n for _, n in timers(c)] != want]
    # tap.convolve~ 2026-12-22: the queue is declared after the attribute whose setter sets it
    conv = """class x {
    attribute<bool> normalize{this, "normalize", true, setter{MIN_FUNCTION{
        m_rebuild.set();
        return {args[0]};
    }}};
    queue<> m_rebuild{this, MIN_FUNCTION{ return {}; }};
};"""
    fixed = conv.replace('    queue<> m_rebuild{this, MIN_FUNCTION{ return {}; }};\n', '').replace(
        'class x {\n', 'class x {\n    queue<> m_rebuild{this, MIN_FUNCTION{ return {}; }};\n')
    bad += [c for c, want in [(conv, [('normalize', 'm_rebuild')]), (fixed, [])] if [(a, n) for _, a, n in early(c)] != want]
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
                        text = h.read()
                    n, found = check(text)
                    for line, attr, name in early(text):
                        bad += 1
                        print('%s:%d: attribute "%s" uses %s, which is declared after it (not built yet when its setter first runs)'
                              % (os.path.join(d, f), line, attr, name))
                    for line, name in timers(text):
                        bad += 1
                        print('%s:%d: timer "%s" is not stopped in the destructor' % (os.path.join(d, f), line, name))
                    messages += n
                    bad += len(found)
                    for line, name, read in found:
                        print('%s:%d: message "%s" reads args[%s] without looking whether it was sent' % (os.path.join(d, f), line, name, read))
    print('%d messages, %d findings' % (messages, bad))
    return 1 if bad or not messages else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
