import os
import subprocess
import sys
import tempfile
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


class MainHistoryTests(unittest.TestCase):
    def test_save_then_history_in_a_temporary_folder(self):
        # Runs from a temporary working directory, so history.json is
        # created there and never in the repository.
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, PYTHONPATH=REPO_ROOT)

            def run_in_tmp(*args):
                return subprocess.run([sys.executable, "-m", "split_bill", *args],
                                      cwd=tmp, env=env, capture_output=True)

            saved = run_in_tmp("--save", "60", "Ana", "Luis:2")
            self.assertEqual(saved.returncode, 0, saved.stderr.decode("utf-8"))
            self.assertTrue(os.path.exists(os.path.join(tmp, "history.json")))

            listed = run_in_tmp("--history")
            self.assertEqual(listed.returncode, 0)
            stdout = listed.stdout.decode("utf-8")
            self.assertIn("Total: 60,00 €", stdout)
            self.assertIn("  Ana: 20,00 €", stdout)
            self.assertIn("  Luis: 40,00 €", stdout)


if __name__ == "__main__":
    unittest.main()
