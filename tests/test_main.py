import os
import subprocess
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_module(*args):
    return subprocess.run(
        [sys.executable, "-m", "split_bill", *args],
        cwd=REPO_ROOT,
        capture_output=True,
    )


class MainEncodingTests(unittest.TestCase):
    def test_error_message_on_stderr_is_utf8(self):
        result = run_module("60", "Ana", "Luis:0")
        self.assertEqual(result.returncode, 2)
        stderr = result.stderr.decode("utf-8")
        self.assertIn("Peso no válido", stderr)

    def test_euro_sign_on_stdout_is_utf8(self):
        result = run_module("60", "Ana", "Luis:2", "Marta")
        self.assertEqual(result.returncode, 0)
        stdout = result.stdout.decode("utf-8")
        self.assertIn("15,00 €", stdout)


if __name__ == "__main__":
    unittest.main()
