"""
Tests for the tools (no AI / no API key needed).
Run from the project folder:  python -m unittest discover tests -v
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tools


class ToolTests(unittest.TestCase):
    def setUp(self):
        # use a temporary folder so tests never touch your real data/
        self.tmp = tempfile.TemporaryDirectory()
        tools.DATA_DIR = Path(self.tmp.name)
        tools.STATE_FILE = tools.DATA_DIR / "state.json"
        os.environ.pop("AGENT_TODAY", None)

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("AGENT_TODAY", None)

    def plan(self):
        return {r["id"]: r for r in json.loads(tools.get_plan())["plan"]}

    def test_working_days_skip_weekend(self):
        friday = date(2026, 12, 4)
        self.assertEqual(tools.add_working_days(friday, 1), date(2026, 12, 7))   # Monday
        self.assertEqual(tools.add_working_days(friday, 7), date(2026, 12, 15))

    def test_dependencies_come_first(self):
        order = [r["id"] for r in json.loads(tools.get_plan())["plan"]]
        for tid, task in tools.TASKS.items():
            for dep in task["depends_on"]:
                self.assertLess(order.index(dep), order.index(tid), f"{dep} must come before {tid}")

    def test_all_dependencies_exist(self):
        for task in tools.TASKS.values():
            for dep in task["depends_on"]:
                self.assertIn(dep, tools.TASKS)

    def test_every_task_has_official_source(self):
        for task in tools.TASKS.values():
            self.assertTrue(task["sources"], task["id"])

    def test_medical_unlocks_after_reporting(self):
        tools.save_profile("2026-12-04")
        self.assertFalse(self.plan()["medical_screening"]["can_start_now"])
        tools.update_task("airport_to_campus", "done")
        tools.update_task("report_isao", "done")
        self.assertTrue(self.plan()["medical_screening"]["can_start_now"])

    def test_deadlines(self):
        tools.save_profile("2026-12-04")                      # Friday arrival
        p = self.plan()
        self.assertEqual(p["report_isao"]["deadline"], "2026-12-07")
        self.assertEqual(p["medical_screening"]["deadline"], "2026-12-15")
        self.assertEqual(p["send_arrival_info"]["deadline"], "2026-11-27")

    def test_overdue_medical_is_flagged(self):
        tools.save_profile("2026-12-04")
        os.environ["AGENT_TODAY"] = "2026-12-16"               # one day after the medical deadline
        urgent = json.loads(tools.check_deadlines())
        self.assertIn("medical_screening", [r["id"] for r in urgent])
        tools.update_task("medical_screening", "done")
        self.assertNotIn("medical_screening", tools.check_deadlines())

    def test_fee_deadline_uses_semester_start(self):
        tools.save_profile("2026-12-04")
        self.assertIsNone(self.plan()["pay_fees"]["deadline"])          # unknown until semester start is given
        tools.save_profile("2026-12-04", semester_start="2027-01-04")  # Monday
        self.assertEqual(self.plan()["pay_fees"]["deadline"], "2027-01-13")

    def test_renewal_reminder_90_days_before_expiry(self):
        tools.save_profile("2026-12-04", pass_expiry="2027-12-31")
        self.assertEqual(self.plan()["visa_renewal"]["deadline"], "2027-10-02")
        self.assertFalse(self.plan()["visa_renewal"]["can_start_now"])  # needs the first student pass

    def test_bank_is_optional(self):
        tools.save_profile("2026-12-04")
        self.assertTrue(self.plan()["bank_account"]["optional"])
        self.assertFalse(self.plan()["medical_screening"]["optional"])

    def test_no_guides_left_as_draft(self):
        for g in tools.KB_GUIDES["guides"]:
            self.assertNotEqual(g["status"], "draft", g["id"])

    def test_bad_dates_rejected(self):
        self.assertTrue(tools.save_profile("2026-12-04", pass_expiry="next year").startswith("ERROR"))

    def test_privacy_guard(self):
        self.assertTrue(tools.save_profile("2026-12-04", notes="passport E12345678").startswith("REFUSED"))

    def test_bad_inputs_do_not_crash(self):
        self.assertTrue(tools.save_profile("next week").startswith("ERROR"))
        self.assertTrue(tools.update_task("no_such_task", "done").startswith("ERROR"))
        self.assertTrue(tools.update_task("mdac", "finished").startswith("ERROR"))
        self.assertTrue(tools.get_task("xyz").startswith("ERROR"))

    def test_draft_email_is_saved_not_sent(self):
        msg = tools.draft_email("internationaloffice@xmu.edu.my", "Question", "Hello")
        self.assertIn("not sent", msg)
        self.assertEqual(len(list((tools.DATA_DIR / "drafts").glob("*.txt"))), 1)


if __name__ == "__main__":
    unittest.main()
