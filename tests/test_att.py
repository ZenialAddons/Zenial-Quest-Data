import contextlib
import io
import unittest

from pipeline import att

SAMPLE = '''
root(ROOTS.Zones, {
	m(MAP.MOUNT_HYJAL, {
		["description"] = "a ) in a string -- no comment",
		-- q(5, { objective(1, { provider = { "n", 5 } }) })
		n(QUESTS, {
			q(92169, {	-- Paying Back the Pact
				qg = 40833,	-- Tiala Whitemane
				groups = {
					objective(2, {	-- 0/1 Test the Staff
						provider = { "i", 267079 },	-- Staff of the Mountain
					}),
					objective(1, {	-- 0/10 Slay Pact Members
						providers = {
							{ "n", 264570 },	-- 0/3 not the count
							-- { "n", 1 },
							{ "n", 249551 },
						},
						crs = { 7, 8 },
						coord = { 68.8, 50.4, MAP.MOUNT_HYJAL },
					}),
				},
			}),
			q(90750, { groups = { objective(1), }, }),	-- 0/4 behind the quest
			q(6, { lvl = 55 }),
		}),
	}),
});
'''


class AttTest(unittest.TestCase):
    def test_objectives(self):
        got = att.parse(SAMPLE)
        self.assertEqual(sorted(got), [90750, 92169])
        kill, use = got[92169]
        self.assertEqual((kill["n"], kill["count"], kill["text"]), ([264570, 249551, 7, 8], 10, "Slay Pact Members"))
        self.assertEqual(kill["coords"], [(68.8, 50.4, "MOUNT_HYJAL")])
        self.assertEqual((use["items"], use["count"]), ([267079], 1))

    def test_objective_without_a_body(self):
        text = "q(1, { groups = {\n objective(1),\t-- 0/1 Speak with the worker\n objective(2),\n}})"
        one, two = att.parse(text)[1]
        self.assertEqual((one["count"], one["text"]), (1, "Speak with the worker"))
        self.assertNotIn("count", two)

    def test_broken_file(self):
        with self.assertRaises(ValueError):
            att.parse("q(1, { objective(1, { ")
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
            att.load({"a.lua": SAMPLE, "b.lua": "q(1, {"})      # far too few quests


if __name__ == "__main__":
    unittest.main()
