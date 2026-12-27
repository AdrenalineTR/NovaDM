"""Exercise the real subprocess reader without accessing the network."""
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "NovaDM"))
import engine


class ProcessOutput(unittest.TestCase):
    def failure(self, *lines):
        received = []
        command = [sys.executable, "-c", "print(%r); raise SystemExit(1)" % "\n".join(lines)]
        manager = engine.Manager.__new__(engine.Manager)
        with self.assertRaises(RuntimeError) as caught:
            manager.process(command, threading.Event(), received.append)
        self.assertEqual(received, list(lines))
        return str(caught.exception)

    def test_progress_only_goes_to_callback(self):
        message = self.failure("opening stream", 'NDM_PROGRESS {"downloaded_bytes": 12}', "failed")
        self.assertEqual(message, "opening stream\nfailed")

    def test_latest_error_first_even_after_verbose_output(self):
        error = "ERROR: HTTP Error 403: Forbidden"
        message = self.failure("ERROR: HTTP Error 503", "WARNING: timeout", error,
                               *["NDM_PROGRESS {}"] * 40, *["detail " + str(i) for i in range(35)])
        self.assertEqual(message.splitlines()[0], error)
        self.assertNotIn("NDM_PROGRESS", message)
        self.assertFalse(engine.transient_video_error(message))

    def test_split_error_preserves_retry_reason(self):
        detail = "[download] Got error: HTTP Error 503: Service Unavailable"
        message = self.failure("preparing", "ERROR:", "NDM_PROGRESS {}", detail, "x" * 2000)
        self.assertTrue(message.startswith("ERROR:\n" + detail))
        self.assertLessEqual(len(message), 1200)
        self.assertTrue(engine.transient_video_error(message))

    def test_only_progress_uses_fallback(self):
        self.assertEqual(self.failure("NDM_PROGRESS {bad json"), "Araç hata verdi.")

    def test_no_error_marker_keeps_last_five(self):
        self.assertEqual(self.failure(*"1234567"), "3\n4\n5\n6\n7")


if __name__ == "__main__":
    unittest.main()
