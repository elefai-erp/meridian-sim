import json
import unittest

from meridian_sim.engine import library, rules


def reply(**scores):
    base = {d: 80 for d in rules.AI_DIMENSIONS}
    base.update(scores)
    return "```json\n" + json.dumps({"scores": base, "summary": "ok", "gaps": "one"}) + "\n```"


class Rules(unittest.TestCase):
    def test_weeks(self):
        self.assertEqual([rules.week_for(d) for d in (0, 6, 7, 77, 500)], [1, 1, 2, 12, 12])
        self.assertFalse(rules.is_finished(84))
        self.assertTrue(rules.is_finished(91))

    def test_weights_total_100(self):
        self.assertEqual(sum(rules.WEIGHTS.values()), 100)

    def test_marking(self):
        r = rules.parse_assessment(reply(), days_taken=1)
        self.assertEqual(r["scores"]["responsiveness"], 100)
        self.assertEqual(r["overall"], 83)
        self.assertEqual(r["gaps"], ["one"])

    def test_wrong_answer_cannot_pass(self):
        r = rules.parse_assessment(reply(accuracy=10, ownership=100, communication=100,
                                         analytical=100, ai_usage=100), days_taken=1)
        self.assertEqual(r["overall"], rules.PASS_SCORE - 1)

    def test_scores_clamped_and_required(self):
        self.assertEqual(rules.parse_assessment(reply(accuracy=900), 1)["scores"]["accuracy"], 100)
        with self.assertRaises(ValueError):
            rules.parse_assessment('{"scores": {"accuracy": 50}}', 1)
        with self.assertRaises(ValueError):
            rules.parse_assessment("sorry", 1)

    def test_late_work(self):
        self.assertEqual(rules.responsiveness(9), 80)
        self.assertEqual(rules.responsiveness(90), 20)

    def test_unanswered_tasks_count_as_zero(self):
        one = rules.parse_assessment(reply(), 1)
        r = rules.aggregate([one, None])
        self.assertEqual((r["released"], r["completed"], r["passed"]), (2, 1, 1))
        self.assertEqual(r["overall"], 42)
        self.assertEqual(r["band"], "Below Expectations")


class Reminders(unittest.TestCase):
    def due(self, week=1, emailed=0, idle=0, since=None, soon=0, open_tasks=4):
        return rules.reminder_due(week, emailed, idle, since, soon, open_tasks)

    def test_new_week_once(self):
        self.assertIsNone(self.due())  # week 1 is the enrolment email
        self.assertEqual(self.due(week=2), "week")
        self.assertIsNone(self.due(week=2, emailed=2))

    def test_deadline(self):
        self.assertEqual(self.due(soon=2), "due")
        self.assertIsNone(self.due(soon=2, since=5))

    def test_idle_repeats_every_two_days(self):
        self.assertIsNone(self.due(idle=2.9))
        self.assertEqual(self.due(idle=3), "idle")
        self.assertIsNone(self.due(idle=4, since=30))
        self.assertEqual(self.due(idle=5, since=48), "idle")
        self.assertEqual(self.due(idle=60, since=49), "idle")

    def test_nothing_open_means_no_nagging(self):
        self.assertIsNone(self.due(idle=10, open_tasks=0))


class Certificate(unittest.TestCase):
    def data(self, overall):
        report = {"scores": {d: overall for d in rules.WEIGHTS}, "overall": overall, "band": rules.band(overall),
                  "released": 55, "completed": 50, "passed": 40, "narrative": "Good work.\nKeep going.",
                  "strengths": ["a"], "development_areas": ["b"], "recommended_next_steps": ["c"]}
        return {"student": "Asha <b>Rao</b>", "instance": "SIM-1", "certificate_no": "KBA-SIM-1-2026",
                "date": "1 March 2027", "report": report, "tasks": [{"week": 1, "title": "T & Co", "score": None}]}

    def test_pass_gets_certificate_and_text_is_escaped(self):
        from meridian_sim import certificate
        html = certificate.build(self.data(74))
        self.assertIn("Certificate of Completion", html)
        self.assertIn("Asha &lt;b&gt;Rao&lt;/b&gt;", html)
        self.assertNotIn("<b>Rao</b>", html)

    def test_fail_gets_report_only(self):
        from meridian_sim import certificate
        html = certificate.build(self.data(50))
        self.assertNotIn("Certificate of Completion", html)
        self.assertIn("Certificate not issued", html)


class Library(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(len(library.all_scenarios()), 55)
        for week in range(1, rules.TOTAL_WEEKS + 1):
            self.assertGreaterEqual(len(library.for_week(week)), 4, week)

    def test_every_scenario_is_playable(self):
        for slug, s in library.all_scenarios().items():
            self.assertTrue(s["delivery"]["documents"], slug)
            self.assertTrue(all(s["guidance"][k] for k in ("steps", "where_to_look", "ai_help")), slug)
            self.assertTrue(s["consequence"]["message"]["body"], slug)


if __name__ == "__main__":
    unittest.main()
