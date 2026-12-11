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
