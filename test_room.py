"""Run: python3 -m unittest -v test_room   (from ~/council-live)"""
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

os.environ["COUNCIL_LIVE_HOME"] = tempfile.mkdtemp()
import room  # noqa: E402


class RoomTest(unittest.TestCase):
    def setUp(self):
        self.r = "t" + os.urandom(3).hex()

    def test_say_then_events_after(self):
        room.say(self.r, "claude", "plan v1")
        room.say(self.r, "codex", "REVISE: missing tests")
        self.assertEqual([m["who"] for m in room.events(self.r)], ["claude", "codex"])
        self.assertEqual([m["text"] for m in room.events(self.r, after=1)], ["REVISE: missing tests"])

    def test_notes_are_read_once(self):
        room.add_note(self.r, "push harder on point 2")
        self.assertEqual(room.take_notes(self.r), ["push harder on point 2"])
        self.assertEqual(room.take_notes(self.r), [])
        self.assertEqual(room.events(self.r)[-1]["who"], "you")

    def test_challenge_brief_hides_model_names(self):
        room.say(self.r, "claude", "Claude thinks SQLite is enough.")
        room.say(self.r, "codex", "Codex says use Postgres.")
        brief = room.challenge_brief(self.r, key=1, concern="")
        self.assertNotRegex(brief.lower(), r"claude|codex")
        self.assertIn("use Postgres", brief)

    def test_guard_stops_command_when_note_arrives(self):
        import time
        threading.Timer(0.5, room.add_note, (self.r, "use postgres instead")).start()
        t = time.time()
        code, notes = room.guard(self.r, ["sleep", "30"], poll=0.1)
        self.assertEqual(code, room.INTERRUPTED)
        self.assertEqual(notes, ["use postgres instead"])
        self.assertLess(time.time() - t, 5)

    def test_guard_passes_through_when_quiet(self):
        code, notes = room.guard(self.r, ["true"], poll=0.1)
        self.assertEqual((code, notes), (0, []))

    def test_guard_command_line_takes_a_label_after_the_room(self):
        import subprocess, sys
        p = subprocess.run([sys.executable, room.__file__, "guard", self.r, "--label", "Grok", "--", "echo", "--label", "hi"],
                           capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout.strip()), (0, "--label hi"), p.stderr)

    def test_seen_counts_read_messages(self):
        room.add_note(self.r, "a")
        self.assertEqual(room.seen(self.r), 0)
        room.take_notes(self.r)
        self.assertEqual(room.seen(self.r), 1)

    def test_post_needs_token(self):
        srv = room.make_server(self.r, port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_port}/note?room={self.r}"
        req = urllib.request.Request(url, data=json.dumps({"text": "hi"}).encode(), method="POST")
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        self.assertEqual(e.exception.code, 403)
        req.add_header("X-Token", room.TOKEN)
        self.assertEqual(urllib.request.urlopen(req).status, 200)
        feed = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/events?after=0").read())
        self.assertEqual((feed["rows"][0]["text"], feed["seen"]), ("hi", 0))
        srv.shutdown()

    def test_grok_joins_and_is_hidden_from_the_challenger(self):
        room.say(self.r, "claude", "Use SQLite.")
        room.say(self.r, "grok", "Grok by xAI says use Postgres.")
        brief = room.challenge_brief(self.r, key=1, concern="")
        self.assertIn("Speaker B", brief)
        self.assertNotRegex(brief.lower(), r"grok|xai")

    def test_ask_grok_runs_in_an_empty_folder_without_keys(self):
        fake = Path(tempfile.mkdtemp()) / "grok"
        fake.write_text("#!/bin/sh\nls -A | wc -l\necho key=$XAI_API_KEY\nfor a; do last=$a; done\ncat \"$last\"\n")
        fake.chmod(0o755)
        brief = fake.with_name("brief.md"); brief.write_text("review this plan")
        os.environ["XAI_API_KEY"] = "would-be-billed"
        try:
            code, out = room.ask_grok(brief, command=str(fake))
        finally:
            del os.environ["XAI_API_KEY"]
        self.assertEqual((code, out.split()), (0, ["0", "key=", "review", "this", "plan"]))


if __name__ == "__main__":
    unittest.main()
