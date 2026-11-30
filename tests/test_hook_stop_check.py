import json, os, subprocess, unittest
from test_hook_support import HookCase, A, B

NEEDS = "Done.\n\n⏸ NEEDS YOU — Decide\nWhat: x"


class StopCheck(HookCase):
    def git(self, *a):
        subprocess.run(["git", "-C", self.project, *a], check=True, capture_output=True,
                       env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"})

    def repo(self):
        self.git("init", "-q", "-b", "main")
        with open(os.path.join(self.project, ".git", "info", "exclude"), "a") as f:
            f.write(".claude/\n")
        self.git("commit", "-q", "--allow-empty", "-m", "first")

    def transcript(self, text):
        p = os.path.join(self.dir.name, "t.jsonl")
        with open(p, "w") as f:
            f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}) + "\n")
        return p

    def stop(self, **kw):
        return self.run_hook("stop_check.py", {"hook_event_name": "Stop", **kw.pop("event", {})}, **kw)

    def test_not_a_git_checkout_says_nothing(self):
        self.assertEqual(self.stop(), (0, "", ""))

    def test_clean_checkout_with_no_remote_says_nothing(self):
        self.repo()
        self.assertEqual(self.stop(), (0, "", ""))

    def test_uncommitted_and_untracked_files_block(self):
        self.repo()
        open(os.path.join(self.project, "new.txt"), "w").close()
        code, _, err = self.stop()
        self.assertEqual(code, 2)
        self.assertIn("new.txt", err)

    def test_commits_on_no_remote_block_and_pushing_clears_it(self):
        self.repo()
        remote = os.path.join(self.dir.name, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", remote], check=True)
        self.git("remote", "add", "origin", remote)
        code, _, err = self.stop()
        self.assertEqual(code, 2)
        self.assertIn("Commits not on any remote branch", err)
        self.git("push", "-q", "origin", "main")
        self.assertEqual(self.stop(), (0, "", ""))

    def test_does_not_block_twice_in_a_row(self):
        self.repo()
        open(os.path.join(self.project, "new.txt"), "w").close()
        self.assertEqual(self.stop(event={"stop_hook_active": True}), (0, "", ""))

    def test_needs_you_block_in_a_sub_session_is_warned(self):
        self.repo()
        self.settings(conductor_session=A, orchestrator_sessions=[])
        code, _, err = self.stop(event={"transcript_path": self.transcript(NEEDS)}, session="cse_" + B)
        self.assertEqual(code, 2)
        self.assertIn("orchestrator", err)

    def test_needs_you_block_is_fine_for_conductor_desk_and_orchestrators(self):
        self.repo()
        self.settings(conductor_session=A, desk_session="01Ccccccccccccccccccccccc", orchestrator_sessions=["session_" + B])
        for who in ("cse_" + A, "01Ccccccccccccccccccccccc", "cse_" + B):
            self.assertEqual(self.stop(event={"transcript_path": self.transcript(NEEDS)}, session=who), (0, "", ""), who)

    def test_no_block_means_no_warning_and_no_settings_file_means_idle(self):
        self.repo()
        self.settings(conductor_session=A)
        self.assertEqual(self.stop(event={"transcript_path": self.transcript("All done.")}, session="cse_" + B), (0, "", ""))
        os.remove(os.path.join(self.project, ".claude", "conductor.json"))
        self.assertEqual(self.stop(event={"transcript_path": self.transcript(NEEDS)}, session="cse_" + B)[0], 0)


if __name__ == "__main__":
    unittest.main()
