"""Command line interface for one saved DNAME line."""

import os
import sys


def decode(data):
    """Return the exit status and output line for a saved line."""
    if len(data) > 2048:
        return 1, 'error too-large\n'
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return 1, 'error bad-encoding\n'
    if line.endswith('\n'):
        line = line[:-1]
    if '\n' in line or '\r' in line:
        return 1, 'error extra-line\n'

    tokens = []
    i = 0
    while i < len(line):
        if line[i] in ' \t':
            i += 1
            continue
        token = ''
        quoted = line[i] == '"'
        if quoted:
            i += 1
        closed = not quoted
        while i < len(line):
            ch = line[i]
            if ch == '\\':
                token += ch
                i += 1
                if i < len(line):
                    token += line[i]
                    i += 1
                continue
            if quoted and ch == '"':
                i += 1
                closed = True
                break
            if not quoted and ch in ' \t':
                break
            if not quoted and ch in '();"':
                return 1, 'error bad-shape\n'
            token += ch
            i += 1
        if not closed or (quoted and i < len(line) and line[i] not in ' \t'):
            return 1, 'error bad-shape\n'
        tokens.append(token)
    if not tokens:
        return 1, 'error bad-shape\n'
    first = tokens[0]
    if first.isascii() and first.isalpha():
        if first.upper() != 'DNAME':
            return 1, 'error bad-type\n'
        tokens = tokens[1:]
    if len(tokens) != 1:
        return 1, 'error bad-shape\n'
    name = tokens[0]
    labels = [[]]
    non_ascii = False
    i = 0
    while i < len(name):
        ch = name[i]
        if ch == '\\':
            i += 1
            if i == len(name):
                return 1, 'error bad-escape\n'
            ch = name[i]
            if '0' <= ch <= '9':
                digits = name[i:i + 3]
                if len(digits) != 3 or any(c < '0' or c > '9' for c in digits) or int(digits) > 255:
                    return 1, 'error bad-escape\n'
                labels[-1].append(int(digits))
                i += 3
                continue
            non_ascii = non_ascii or ord(ch) > 127
            labels[-1].append(ord(ch))
        elif ch == '.':
            labels.append([])
        else:
            non_ascii = non_ascii or ord(ch) > 127
            labels[-1].append(ord(ch))
        i += 1
    if name == '.':
        return 0, 'name: .\n'
    if len(labels) < 2 or labels[-1] or any(not label or len(label) > 63 for label in labels[:-1]):
        return 1, 'error bad-name\n'
    if non_ascii:
        return 1, 'error bad-name\n'
    if 1 + sum(len(label) + 1 for label in labels[:-1]) > 255:
        return 1, 'error bad-name\n'
    if any(octet == 32 or octet > 255 for label in labels[:-1] for octet in label):
        return 1, 'error bad-name\n'
    rendered = []
    for label in labels[:-1]:
        rendered.append(''.join(chr(o) if (48 <= o <= 57 or 65 <= o <= 90 or 97 <= o <= 122 or o in (45, 95)) else '\\%03d' % o for o in label))
    return 0, 'name: ' + '.'.join(rendered) + '.\n'


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ('-h', '--help'):
        sys.stdout.write('usage: dname-rr-check <file>\n')
        return 0
    if len(argv) != 1 or not argv[0] or argv[0].startswith('-') or any(c in argv[0] for c in '\n\r\0'):
        sys.stderr.write('dname-rr-check: usage error\n')
        return 2
    try:
        fd = os.open(argv[0], os.O_RDONLY)
        try:
            data = os.read(fd, 2049)
        finally:
            os.close(fd)
    except OSError:
        sys.stderr.write('dname-rr-check: unreadable\n')
        return 2
    status, output = decode(data)
    sys.stdout.write(output)
    return status


if __name__ == '__main__':
    sys.exit(main())
