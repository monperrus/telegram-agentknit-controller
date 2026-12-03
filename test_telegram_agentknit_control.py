"""Tests for telegram-agentknit-control.py's agent card (agentknit itself is stubbed)."""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest

sys.modules.setdefault("agentknit", types.ModuleType("agentknit"))
MODULE_PATH = pathlib.Path(__file__).with_name("telegram-agentknit-control.py")
SPEC = importlib.util.spec_from_file_location("telegram_agentknit_control", MODULE_PATH)
controller = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(controller)


class AgentCardTests(unittest.TestCase):
    def test_card_defaults_and_inbox(self):
        card = controller.agent_card("ops_bot", host="h")
        self.assertEqual(card, {"name": "ops", "telegram": "@ops_bot",
                                "responsibility": "agentknit on h driven from Telegram (@ops_bot)"})
        self.assertEqual(controller.agent_card("ops_bot", "t", host="h", user="u")["inbox"], "u:t")

    def test_write_replaces_this_bots_dead_cards_and_keeps_other_bots_last_seen_card(self):
        with tempfile.TemporaryDirectory() as d:
            mine = pathlib.Path(d) / "999999999.json"  # a dead process: this bot's previous run
            mine.write_text(json.dumps({"name": "b"}))
            other = pathlib.Path(d) / "999999998.json"  # a dead process of another bot: its last-seen record
            other.write_text(json.dumps({"name": "c"}))
            alive = pathlib.Path(d) / f"{os.getppid()}.json"
            alive.write_text(json.dumps({"name": "b"}))
            path = controller.write_agent_card({"name": "b", "telegram": "@b"}, d, pid=os.getpid())
            self.assertEqual(json.loads(pathlib.Path(path).read_text()), {"name": "b", "telegram": "@b"})
            self.assertFalse(mine.exists())
            self.assertTrue(other.exists())
            self.assertTrue(alive.exists())

    def test_deploy_facts_name_the_unit_and_the_checkout(self):
        with tempfile.TemporaryDirectory() as d:
            cgroup = pathlib.Path(d) / "cgroup"
            cgroup.write_text("0::/user.slice/user-1005.slice/user@1005.service/app.slice/telegram-agentknit-controller.service\n")
            repo = pathlib.Path(d) / "repo"
            subprocess.run(["git", "init", "-q", "-b", "trunk", str(repo)], check=True)
            (repo / "bot.py").write_text("")
            facts = controller.deploy_facts(str(repo / "bot.py"), str(cgroup))
            self.assertEqual(facts, {"backend": "agentknit", "unit": "telegram-agentknit-controller",
                                     "repo": str(repo.resolve()), "branch": "trunk"})
            (repo / "sub").mkdir()
            (repo / "sub" / "bot.py").write_text("")  # inside a bigger checkout (a host tracking / in git)
            self.assertEqual(controller.deploy_facts(str(repo / "sub" / "bot.py"), "/nonexistent")["repo_kind"], "system")
            self.assertEqual(controller.deploy_facts("/nonexistent/bot.py", "/nonexistent"), {"backend": "agentknit"})


if __name__ == "__main__":
    unittest.main()
