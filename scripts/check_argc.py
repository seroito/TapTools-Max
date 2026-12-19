#!/usr/bin/env python3
"""Does a message handler read arguments that Max may not have sent? One file for every Max project.

Usage:  check_argc.py [--known FILE] FOLDER_OR_FILE...
        check_argc.py --self-test

A handler registered with A_GIMME gets (symbol, count, atoms). The user can always send the message without arguments;
the atoms are then not there, and argv[0] is whatever lies in memory (or a crash). Found 2026-12-16: jcom.cueManager read
argv[0] of a "wait" without a number. Looked at: functions with parameters "long/short/int COUNT, t_atom *ATOMS". Reported
(exit status 1): a read of ATOMS[...], *ATOMS, ATOMS->... or atom_get...(ATOMS) that no test of the count stands before:
neither in an enclosing if/for/while/switch/case, nor in the same condition, nor an earlier "if (count ...) return".
Also reported: a loop up to and including the count that reads ATOMS[index] (jcom.cueManager, every cue line).
It does not judge whether the test is the right one (argc > 1 for argv[1]), with one exception: a read past the first
atom (ATOMS[1], ATOMS[2], ... or ATOMS after ATOMS++ / ATOMS +=) under tests that only say the count is not 0 (if (argc),
argc > 0, argc >= 1, argc != 0; if (!argc) return): boids2d/boids3d's set_pos read 2-3 atoms after "if (argc)" (2026-12-19).
A function that lowers the count as it moves the pointer (argc--, argv++: jcom.parameter, the SDK's uitester) is fine.
Before fixing a finding, follow every caller (2026-12-16): jcom.parameter passes a count of 0 with a valid current value,
so "count ? value : 0" would have set jcom.ui's gain to 0. Max's atom_get... functions return 0 or the empty name for NULL.
Places looked at and found harmless: --known FILE, one per line: file<TAB>function ("#" = comment).
"""
import os
import re
import sys

FUNC = re.compile(r'\b([A-Za-z_]\w*)\s*\(([^(){};]*?\b(?:long|short|int|TTInt32|AtomCount)\s+(\w+)\s*,\s*(?:const\s+)?(?:t_atom_ptr|AtomPtr|t_atom|Atom)\b\s*\*?\s*(\w+)\s*(?:\[\s*\])?[^(){};]*)\)\s*\{')
JUMP = re.compile(r'\b(return|goto|break|continue|throw)\b')


def strip(text):
    """Comments and strings to spaces, same length and lines."""
    def blank(m):
        return re.sub(r'[^\n]', ' ', m.group(0))
    return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', blank, text, flags=re.S)


def close(s, i, a, b):
    """Index of the bracket that closes s[i]."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == a:
            depth += 1
        elif s[j] == b:
            depth -= 1
            if not depth:
                return j
    return len(s) - 1


def statement_end(s, i):
    """End of the statement that starts at i: a block, an if with its else, or up to the semicolon."""
    while i < len(s) and s[i].isspace():
        i += 1
    if i >= len(s):
        return i
    if s[i] == '{':
        return close(s, i, '{', '}') + 1
    m = re.compile(r'(if|for|while|switch)\b\s*\(').match(s, i)
    if m:
        end = statement_end(s, close(s, m.end() - 1, '(', ')') + 1)
        e = re.compile(r'\s*else\b').match(s, end)
        return statement_end(s, e.end()) if m.group(1) == 'if' and e else end
    depth = 0
    for j in range(i, len(s)):
        if s[j] in '({[':
            depth += 1
        elif s[j] in ')}]':
            depth -= 1
            if depth < 0:
                return j
        elif s[j] == ';' and not depth:
            return j + 1
    return len(s)


def findings(text):
    """(line, function, read) for each read without a test of the count before it."""
    out = []
    s = strip(text)
    for f in FUNC.finditer(s):
        name, count, atoms = f.group(1), f.group(3), f.group(4)
        if name in ('if', 'for', 'while', 'switch'):
            continue
        start = f.end() - 1
        end = close(s, start, '{', '}')
        body = s[start:end]
        # variables set from the count stand for it
        names = {count}
        for m in re.finditer(r'\b(\w+)\s*=\s*[^;=]*\b%s\b' % count, body):
            names.add(m.group(1))
        cnt = re.compile(r'\b(%s)\b' % '|'.join(map(re.escape, names)))
        safe, strong = [], []         # strong: a test that says more than "the count is not 0"
        c_ = r'\(*\s*(?:%s)\s*\)*' % cnt.pattern
        nonzero = re.compile(r'\s*%s\s*(?:(?:>|!=)\s*0|>=\s*1)?\s*$' % c_)
        zero = re.compile(r'\s*(?:!\s*%s|%s\s*(?:==\s*0|<\s*1|<=\s*0))\s*$' % (c_, c_))
        for m in re.finditer(r'\b(if|for|while|switch)\s*\(', body):
            c = close(body, m.end() - 1, '(', ')')
            stop = statement_end(body, c + 1)
            cond = body[m.end():c]
            if not cnt.search(cond):
                continue
            safe.append((m.start(), stop))
            weak = m.group(1) == 'if' and nonzero.match(cond)
            if not weak:
                strong.append((m.start(), stop))
            e = re.compile(r'\s*else\b').match(body, stop) if m.group(1) == 'if' else None
            if m.group(1) == 'if':
                first = stop
                if e:
                    safe.append((e.end(), statement_end(body, e.end())))
                    strong.append(safe[-1])
                if JUMP.search(body[c:first]):
                    safe.append((first, len(body)))
                    if not zero.match(cond):
                        strong.append(safe[-1])
        read = re.compile(r'(?<![\w.>&*])%s\s*(\[|->)|(?<![\w)\]])\*\s*%s\b(?!\s*[,=])|\batom_get\w+\s*\(\s*&?\s*%s\b' % ((re.escape(atoms),) * 3))
        for m in read.finditer(body):
            if any(a <= m.start() < b for a, b in safe):
                walks = re.search(r'(?:%s)\s*(?:--|-=)|--\s*(?:%s)\b' % (cnt.pattern, cnt.pattern), body)
                later = re.match(r'%s\s*\[\s*([1-9]\d*)\s*\]' % re.escape(atoms), body[m.start():]) or \
                    not walks and re.search(r'(?:\b%s\s*(?:\+\+|\+=|=\s*%s\s*\+)|\+\+\s*%s\b)' % ((re.escape(atoms),) * 3),
                              body[:m.start()])
                if later and not any(a <= m.start() < b for a, b in strong):
                    out.append((s.count('\n', 0, start + m.start()) + 1, name, 'past the first atom, but the test only '
                                'says the count is not 0: ' + ' '.join(body[m.start():].split(';')[0].split())[:60]))
                continue
            line_start = body.rfind(';', 0, m.start()) + 1
            if cnt.search(body[line_start:m.start()]) and re.search(r'\?|&&|\|\|', body[line_start:m.start()]):
                continue
            rest = body[m.start():].split(';')[0]
            if re.match(re.escape(atoms) + r'\s*\[[^]]*\]\s*(\.\w+(\.\w+)?\s*)?=[^=]', rest):
                continue                                       # written, not read
            out.append((s.count('\n', 0, start + m.start()) + 1, name, 'without a test of the count: ' + ' '.join(rest.split())[:70]))
        # a loop that runs up to and including the count, with that variable as the index: one atom past the end
        for m in re.finditer(r'\b(?:for|while)\s*\(', body):
            c = close(body, m.end() - 1, '(', ')')
            v = re.search(r'\b(\w+)\s*<=\s*%s\s*(?:;|$|&&|\))' % count, body[m.end():c])
            if not v:
                continue
            stop = statement_end(body, c + 1)
            part = body[m.start():stop]
            if re.match(r'\s*;', body[c + 1:]) and body[:m.start()].rstrip().endswith('}'):      # do { ... } while (...);
                opened = [i for i in range(m.start()) if body[i] == '{' and close(body, i, '{', '}') == len(body[:m.start()].rstrip()) - 1]
                part = body[opened[0]:m.start()] if opened else part
            i = re.escape(v.group(1))
            if re.search(r'\b%s\s*(\[\s*%s\s*\]|\+\s*%s\b(?!\s*-))' % (re.escape(atoms), i, i), part):
                out.append((s.count('\n', 0, start + m.start()) + 1, name, 'one past the end: loop with ' + v.group(0).strip('; )')))
    return out


SAMPLES = [   # (code, number of findings)
    ('void a(X* me, SymbolPtr s, short iArgC, AtomPtr iArgV) { me->v = iArgV[0].a_w.w_float; }', 1),    # Litter Power's spelling
    ('void a(X* me, Symbol* s, short iArgC, Atom* iArgV) { if (iArgC > 0) me->v = iArgV->a_w.w_float; }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (atom_gettype(&argv[0]) == A_LONG) f(); }', 1),
    ('void a(t_x *x, t_symbol *s, long ac, t_atom *av) { x->v = atom_getlong(av); }', 1),
    ('void a(t_x *x, t_symbol *s, short argc, t_atom *argv) { if (argv->a_type == A_SYM) f(); }', 1),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (s == w) { if (argv[0].a_type) f(); return; } if (argc) g(); }', 1),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc && atom_gettype(&argv[0]) == A_LONG) f(); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (!argc) return; x->v = atom_getlong(argv); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc < 1) { e(); return; } x->v = atom_getlong(argv); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { long i; for (i=0; i<argc; i++) f(atom_getfloat(argv+i)); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc == 2) f(argv[0]); else if (argc == 1) g(argv[0]); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { // argv[0]\n /* atom_getlong(argv) */ post("argv[0]"); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { b(x, s, argc, argv); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { x->v = argc ? atom_getlong(argv) : 0; }', 0),
    ('void a(t_x *x, long *pos, long argc, t_atom *argv) { long i = 0; if (argc) { do { if (atom_gettype(&argv[i])) f(); i++; } while (i <= argc); } }', 1),
    ('void a(t_x *x, long *pos, long argc, t_atom *argv) { long i = 0; if (argc) { do { if (atom_gettype(&argv[i])) f(); i++; } while (i < argc); } }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { long i; for (i = 0; i <= argc; i++) f(atom_getfloat(argv+i)); }', 1),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { long i; for (i = 1; i <= argc; i++) f(argv[i-1]); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { switch (argc) { case 1: f(argv[0]); break; } }', 0),
    # past the first atom after a test that only says "not 0" (boids2d set_pos, 2026-12-19)
    ('void a(F b, Symbol *m, short argc, Atom *argv) { int id; if(argc) { id = argv->a_w.w_long; argv++; '
     'for(i=0;i<2;i++) { if(argv->a_type == A_FLOAT) { t[i] = argv->a_w.w_float; argv++; } } } }', 2),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc > 0) f(argv[0], argv[1]); }', 1),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (!argc) return; f(argv[2]); }', 1),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc > 1) f(argv[0], argv[1]); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc < 2) return; f(argv[1]); }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc) { for (i = 0; i < argc; i++) { f(argv); argv++; } } }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc == 3) { f(argv[0]); argv++; g(argv->a_w.w_long); } }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc) { if (argc > 1) f(argv[1]); } }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc) { f(argv); argc--; argv++; if (argc) g(argv->a_w.w_sym); } }', 0),
    ('void a(t_x *x, t_symbol *s, long argc, t_atom *argv) { if (argc--) r = atom_getfloat(argv++); if (argc--) g = atom_getfloat(argv++); }', 0),
]


def main(argv):
    if argv == ['--self-test']:
        bad = [(c, n, findings(c)) for c, n in SAMPLES if len(findings(c)) != n]
        for c, n, got in bad:
            print('self-test: expected %d, got %r: %s' % (n, got, c))
        print('self-test: %d examples, %d wrong' % (len(SAMPLES), len(bad)))
        return 1 if bad else 0
    known = {}
    if argv[:1] == ['--known'] and len(argv) > 1:
        with open(argv[1], encoding='utf-8') as f:
            for line in f:
                if line.strip() and not line.startswith('#'):
                    known[tuple(line.rstrip('\n').split('\t')[:2])] = False
        argv = argv[2:]
    if not argv or any(a.startswith('-') or not os.path.exists(a) for a in argv):
        print(__doc__)
        return 2
    files = []
    for a in argv:
        if os.path.isfile(a):
            files.append(a)
        for folder, dirs, names in os.walk(a):
            dirs[:] = sorted(d for d in dirs if d not in ('build', '.git', 'max-sdk-base', 'max-includes', 'node_modules'))
            files += [os.path.join(folder, n) for n in sorted(names) if n.endswith(('.c', '.cpp', '.h', '.cc', '.mm'))]
    bad = 0
    for path in files:
        with open(path, encoding='utf-8', errors='replace') as f:
            text = f.read()
        name = os.path.normpath(path).replace(os.sep, '/')
        for line, func, read in findings(text):
            if (name, func) in known:
                known[(name, func)] = True
                continue
            bad += 1
            print('%s:%d: %s reads %s' % (name, line, func, read))
    for (name, func), used in known.items():
        if not used and any(os.path.normpath(p).replace(os.sep, '/') == name for p in files):
            bad += 1
            print('%s: %s is in the list of known places, but nothing is reported there any more' % (name, func))
    print('%d files, %d findings' % (len(files), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
