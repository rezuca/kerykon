import asyncio, inspect, os, sqlite3, tempfile, unittest
from pathlib import Path
import kerykon.cli, kerykon.core, kerykon.bot, kerykon.tools, kerykon.vault, kerykon.subagent, kerykon.skills, kerykon.tui

class TestKerykon(unittest.TestCase):
    def test_tools_count(self):
        self.assertEqual(len(kerykon.tools.TOOLS), 46)

    def test_reply_cache_skips_personal(self):
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE reply_cache(h TEXT PRIMARY KEY, answer TEXT, ts REAL)")
            kerykon.vault.set_cached(db, "hello world", "Hi there, ready to help!")
            self.assertEqual(kerykon.vault.get_cached(db, "hello world"), "Hi there, ready to help!")
            kerykon.vault.set_cached(db, "order me my usual drink", "Black coffee, no sugar.")
            self.assertIsNone(kerykon.vault.get_cached(db, "order me my usual drink"))
        finally:
            db.close()

    def test_seed_workspace_skills(self):
        with tempfile.TemporaryDirectory() as td:
            kerykon.skills.seed_workspace(Path(td))
            self.assertGreaterEqual(len(list((Path(td) / "skills").glob("*.md"))), 100)

    def test_run_sandbox_strips_secrets(self):
        os.environ["KERYKON_SECRET_TEST"] = "topsecret"
        with tempfile.TemporaryDirectory() as td:
            kw = {k: None for k in inspect.signature(kerykon.tools.run_tool).parameters}
            kw.update({
                "name": "run_sandbox",
                "args": {"lang": "python", "code": "import os; print(os.getenv('KERYKON_SECRET_TEST', 'ISOLATED'))"},
                "home": Path(td),
            })
            out = asyncio.run(kerykon.tools.run_tool(**kw))
            self.assertIn("ISOLATED", out)
            self.assertNotIn("topsecret", out)

if __name__ == "__main__":
    unittest.main()


class TestSelfHeal(unittest.TestCase):
    def test_self_heal_import_and_healthy(self):
        import kerykon.heal as heal
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            heal.HOME = Path(td)
            heal.CRASH_LOG = heal.HOME / "crash.log"
            heal.HEAL_STATE = heal.HOME / "heal_state.json"
            self.assertIn("healthy", heal.attempt_heal(lambda _: "{}"))
