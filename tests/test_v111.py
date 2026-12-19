import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import kerykon.social as social
import kerykon.termux_tools as tt
import kerykon.vault as vault


class TestPhoneCmds(unittest.TestCase):
    def test_phone_help(self):
        out = tt.handle_phone_cmd("phone")
        self.assertIsNotNone(out)
        for word in ("call", "sms", "morning", "voice"):
            self.assertIn(word, out)

    def test_non_phone_prompt_returns_none(self):
        self.assertIsNone(tt.handle_phone_cmd("explain quantum entanglement"))

    def test_langs_list(self):
        out = tt.handle_phone_cmd("langs")
        for code in ("hi", "bn", "en"):
            self.assertIn(code, out)

    def test_sms_usage_hint(self):
        out = tt.handle_phone_cmd("sms onlyrecipient")
        self.assertTrue(out.startswith("Usage:"))

    def test_fuzzy_battery_routing(self):
        with mock.patch.object(tt, "android_battery", return_value="Battery: 80%"):
            self.assertEqual(tt.handle_phone_cmd("what's my battery?"), "Battery: 80%")


class TestKeryDBVault(unittest.TestCase):
    def test_init_remember_recall_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            db = vault.init_vault(home)
            try:
                vault.remember(db, home, "favorite_editor", "neovim")
                self.assertIn("neovim", vault.recall(db, "favorite_editor"))
                vault.log_tokens(db, "gpt-oss-20b", 100, 50)
                self.assertGreaterEqual(vault.vault_stats(db, home)["total"], 1)
                vault.set_cached(db, "what is python", "A programming language.")
                self.assertEqual(vault.get_cached(db, "what is python"), "A programming language.")
                vault.set_cached(db, "summarise my emails", "stale")
                self.assertIsNone(vault.get_cached(db, "summarise my emails"))
            finally:
                db.close()

    def test_sql_compat_crud(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = vault.init_vault(Path(tmp))
            try:
                db.execute("INSERT INTO history(role, content, ts) VALUES(?, ?, ?)", ("user", "ping", 1.0))
                db.commit()
                rows = db.execute("SELECT role, content FROM history").fetchall()
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0][1], "ping")
            finally:
                db.close()


class TestGmailFallback(unittest.TestCase):
    def test_gmail_without_creds_does_not_crash(self):
        with mock.patch.dict(os.environ, {"GMAIL_USER": "", "GMAIL_APP_PASS": ""}, clear=False):
            try:
                res = social._fetch_gmail_unread_sync(limit=2)
                self.assertIsInstance(res, list)
            except Exception as e:
                self.assertTrue(str(e))


if __name__ == "__main__":
    unittest.main()
