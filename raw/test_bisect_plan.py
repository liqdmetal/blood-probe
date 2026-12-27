import math
import unittest

import bisect_plan


def revisions(count=16):
    return [f"{i:040x}" for i in range(count)]


class FindTransitionTests(unittest.TestCase):
    def test_finds_every_transition_position(self):
        revs = revisions(16)
        for boundary in range(1, len(revs)):
            seen = []

            def probe(sha, boundary=boundary):
                seen.append(sha)
                return revs.index(sha) >= boundary

            result = bisect_plan.find_transition(revs, probe)
            self.assertEqual(result.index, boundary)
            self.assertEqual(result.revision, revs[boundary])
            self.assertEqual(result.previous, revs[boundary - 1])
            self.assertEqual(result.probes, len(seen))
            self.assertEqual(len(seen), len(set(seen)), "probe must not repeat a revision")
            self.assertEqual(seen[0], revs[0])
            self.assertEqual(seen[1], revs[-1])
            self.assertLessEqual(len(seen), math.ceil(math.log2(len(revs))) + 2)

    def test_two_revisions_need_only_endpoints(self):
        revs = revisions(2)
        seen = []

        def probe(sha):
            seen.append(sha)
            return sha == revs[1]

        result = bisect_plan.find_transition(revs, probe)
        self.assertEqual((result.index, result.revision, result.previous, result.probes),
                         (1, revs[1], revs[0], 2))
        self.assertEqual(seen, [revs[0], revs[1]])

    def test_checks_endpoints_before_search(self):
        revs = revisions(8)
        seen = []

        def first_new(sha):
            seen.append(sha)
            return True

        with self.assertRaises(bisect_plan.BisectError) as raised:
            bisect_plan.find_transition(revs, first_new)
        self.assertIn("already new", str(raised.exception))
        self.assertEqual(seen, [revs[0]])

        seen.clear()

        def last_old(sha):
            seen.append(sha)
            return False

        with self.assertRaises(bisect_plan.BisectError) as raised:
            bisect_plan.find_transition(revs, last_old)
        self.assertIn("still old", str(raised.exception))
        self.assertEqual(seen, [revs[0], revs[-1]])

    def test_single_revision_has_no_transition(self):
        revs = revisions(1)
        for answer in (True, False):
            with self.assertRaises(bisect_plan.BisectError):
                bisect_plan.find_transition(revs, lambda sha, answer=answer: answer)

    def test_unknown_or_failed_probe_aborts(self):
        revs = revisions(8)
        for bad in (None, 0, 1, "new", 1.0):
            def probe(sha, bad=bad):
                if sha == revs[0]:
                    return False
                if sha == revs[-1]:
                    return True
                return bad

            with self.assertRaises(bisect_plan.BisectError) as raised:
                bisect_plan.find_transition(revs, probe)
            self.assertRegex(str(raised.exception), r"expected True or False")

        def fails(sha):
            if sha == revs[0]:
                return False
            if sha == revs[-1]:
                return True
            raise RuntimeError("callout timed out")

        with self.assertRaises(bisect_plan.BisectError) as raised:
            bisect_plan.find_transition(revs, fails)
        self.assertIn("callout timed out", str(raised.exception))
        self.assertIn(revs[3], str(raised.exception))

        def abort(sha):
            raise bisect_plan.BisectError("stop")

        with self.assertRaises(bisect_plan.BisectError) as raised:
            bisect_plan.find_transition(revs, abort)
        self.assertEqual(str(raised.exception), "stop")

    def test_invalid_revisions(self):
        cases = [
            ([], "empty"),
            ("abc123", "not one string"),
            (b"abc123", "not one string"),
            (123, "ordered sequence"),
            (["a", "a"], "duplicate"),
            (["a", ""], "non-empty"),
            (["a", "has space"], "without spaces"),
            (["a", "b\n"], "without spaces"),
            (["a", 7], "non-empty"),
            ([" "], "non-empty"),
        ]
        for value, needle in cases:
            with self.assertRaises(bisect_plan.BisectError, msg=repr(value)) as raised:
                bisect_plan.find_transition(value, lambda sha: True)
            self.assertIn(needle, str(raised.exception), repr(value))

    def test_probe_must_be_callable(self):
        with self.assertRaises(bisect_plan.BisectError):
            bisect_plan.find_transition(revisions(4), ["not", "callable"])

    def test_inputs_are_not_changed(self):
        revs = revisions(6)
        original = list(revs)
        result = bisect_plan.find_transition(revs, lambda sha: revs.index(sha) >= 4)
        self.assertEqual(revs, original)
        self.assertEqual(result.index, 4)
        self.assertEqual(result.as_dict(), {"index": 4, "revision": revs[4],
                                            "previous": revs[3], "probes": result.probes})

    def test_tuple_input_and_example_sha_ids(self):
        revs = ("0" * 40, "1" * 40, "2" * 40, "3" * 40, "4" * 40)
        frozen = set(revs[:2])
        result = bisect_plan.find_transition(revs, lambda sha: sha not in frozen)
        self.assertEqual(result.revision, "2" * 40)
        self.assertEqual(result.previous, "1" * 40)


if __name__ == "__main__":
    unittest.main()
