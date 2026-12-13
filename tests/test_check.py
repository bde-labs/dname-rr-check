import json
import os
import subprocess
import sys
import unittest

from dname_rr_check import survey
from dname_rr_check.cli import decode, main


class Capture:
    def __init__(self):
        self.value = ''

    def write(self, value):
        self.value += value


def run_module(module, *args, env=None):
    return subprocess.run([sys.executable, '-B', '-m', module, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)


class CheckTests(unittest.TestCase):
    def test_file_cases(self):
        with open('tests/cases.json', encoding='utf-8') as source:
            cases = json.load(source)
        for case in cases:
            with self.subTest(name=case['name']):
                result = run_module('dname_rr_check', 'samples/cases/' + case['name'] + '.txt')
                self.assertEqual((result.returncode, result.stdout, result.stderr), (case['exit'], case['stdout'].encode(), case['stderr'].encode()))

    def test_memory_cases(self):
        cases = {
            'crlf': (b'DNAME target.sample.test.\r\n', 'extra-line'),
            'cr-only': (b'DNAME target.sample.test.\r', 'extra-line'),
            'vtab-not-separator': (b'DNAME\x0btarget.sample.test.\n', 'name: DNAME\\011target.sample.test.'),
            'form-feed': (b'DNAME\x0ctarget.sample.test.\n', 'name: DNAME\\012target.sample.test.'),
            'raw-nul': (b'DNAME a\x00.sample.test.\n', 'name: a\\000.sample.test.'),
            'raw-high': ('DNAME é.sample.test.\n'.encode(), 'bad-name'),
            'bad-encoding': (b'\xff.\n', 'bad-encoding'),
            'bad-encoding-before-cr': (b'\xff\r\n', 'bad-encoding'),
            'unicode-digit': ('DNAME \\٠00.\n'.encode(), 'bad-name'),
            'escape-second-high': ('DNAME \\1é0.\n'.encode(), 'bad-escape'),
            'lone-vtab': (b'\x0b\n', 'bad-name'),
            'too-large-nul': (b'A' * 2048 + b'\x00', 'too-large'),
            'cap-invalid-utf8': (b'\xff' * 2048, 'bad-encoding'),
            'too-large-prefix': (b'DNAME a.\n' + b'A' * 2049, 'too-large'),
        }
        for name, (data, expected) in cases.items():
            with self.subTest(name=name):
                success = expected.startswith('name: ')
                self.assertEqual(decode(data), (0 if success else 1, (expected if success else 'error ' + expected) + '\n'))

    def test_cli(self):
        for name, args in {
            'help-h': ['-h'], 'help-long': ['--help'],
            'help-with-file': ['-h', 'samples/clean.txt'], 'missing-arg': [],
            'extra-arg': ['samples/clean.txt', 'samples/failing.txt'],
            'dash-arg': ['-'], 'unknown-flag': ['--nope'], 'empty-arg': [''],
            'newline-arg': ['bad\npath'], 'cr-arg': ['bad\rpath'],
            'missing-file': ['samples/does-not-exist'], 'directory': ['samples'],
        }.items():
            with self.subTest(name=name):
                result = run_module('dname_rr_check', *args)
                if name in ('help-h', 'help-long'):
                    expected = (0, b'usage: dname-rr-check <file>\n', b'')
                else:
                    message = b'unreadable' if name in ('missing-file', 'directory') else b'usage error'
                    expected = (2, b'', b'dname-rr-check: ' + message + b'\n')
                self.assertEqual((result.returncode, result.stdout, result.stderr), expected)
        with self.subTest(name='help-columns'):
            a = run_module('dname_rr_check', '-h', env={'COLUMNS': '40'})
            b = run_module('dname_rr_check', '-h', env={'COLUMNS': '80'})
            self.assertEqual(a.stdout, b.stdout)
        with self.subTest(name='nul-arg'):
            out, err = Capture(), Capture()
            old_out, old_err = sys.stdout, sys.stderr
            try:
                sys.stdout, sys.stderr = out, err
                status = main(['bad\0path'])
            finally:
                sys.stdout, sys.stderr = old_out, old_err
            self.assertEqual((status, out.value, err.value), (2, '', 'dname-rr-check: usage error\n'))

    def test_modules(self):
        for module in ('dname_rr_check', 'dname_rr_check.cli'):
            for path, status, output in [('samples/clean.txt', 0, b'name: target.sample.test.\n'), ('samples/failing.txt', 1, b'error bad-name\n')]:
                with self.subTest(module=module, path=path):
                    result = run_module(module, path)
                    self.assertEqual((result.returncode, result.stdout, result.stderr), (status, output, b''))

    def test_survey(self):
        for name, entries, expected in [
            ('survey-git-dir', [('src', False, False), ('.git', True, False)], True),
            ('survey-git-link', [('.git', True, True)], False),
            ('survey-other-link', [('a', False, True)], False),
        ]:
            with self.subTest(name=name):
                self.assertEqual(survey(entries), expected)


if __name__ == '__main__':
    unittest.main()
