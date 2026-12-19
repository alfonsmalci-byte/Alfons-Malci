"""QA oracle for constrained planning with explicitly supplied, synthetic facts.

This is not a chat engine, and does not infer a fact from an option's name.
Unknown hard constraints never make an alternative eligible. The oracle can
return a tie or no recommendation rather than invent a preference.
"""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Option:
    key: str
    cents: int | None
    minutes: int | None
    interruption: bool | None
    benefit: int


@dataclass(frozen=True)
class Scenario:
    options: tuple[Option, ...]
    cap_cents: int
    cap_minutes: int


def validate(s):
    if not s.options or len({o.key for o in s.options}) != len(s.options):
        raise ValueError("alternatives must have distinct identifiers")
    integer = lambda v: type(v) is int and v >= 0
    if not integer(s.cap_cents) or not integer(s.cap_minutes):
        raise ValueError("caps must be nonnegative integers")
    for o in s.options:
        if not o.key or not integer(o.benefit):
            raise ValueError("missing identifier or invalid benefit")
        if any(v is not None and not integer(v) for v in (o.cents, o.minutes)):
            raise ValueError("cannot interpret amount or duration")
        if o.interruption is not None and type(o.interruption) is not bool:
            raise ValueError("invalid interruption flag")


def decide(s):
    """Apply the requested objectives: cap price/time; uninterrupted; maximize value."""
    validate(s)
    eligible = []
    reasons = {}
    for o in s.options:
        blockers = []
        for metric, val, cap in (("cost", o.cents, s.cap_cents),
                                 ("time", o.minutes, s.cap_minutes)):
            if val is None:
                blockers.append((metric, "unknown"))
            elif val > cap:
                blockers.append((metric, "over_cap"))
        if o.interruption is not False:
            blockers.append(("interruption", "required" if o.interruption else "unknown"))
        reasons[o.key] = tuple(blockers)
        if not blockers:
            eligible.append(o)
    if not eligible:
        return (), reasons, ()
    winners = tuple(o.key for o in eligible if o.benefit == max(x.benefit for x in eligible))
    if len(winners) != 1:
        return winners, reasons, ()
    choice = next(o for o in eligible if o.key == winners[0])
    # Concrete accepted tradeoffs only against another feasible option.
    tradeoffs = tuple((o.key, metric, getattr(choice, attr) - getattr(o, attr))
        for o in eligible if o != choice
        for metric, attr in (("time", "minutes"), ("cost", "cents"))
        if getattr(choice, attr) > getattr(o, attr))
    return winners, reasons, tradeoffs


class GroundedPlanTests(unittest.TestCase):
    def test_phone_plan_does_not_ignore_interruption_or_replace_facts(self):
        # Fictional sample values, not Redmi measurements.
        s = Scenario((Option("A", 0, 5, False, 2), Option("B", 0, 12, False, 3),
                      Option("C", 0, 8, True, 5)), 0, 15)
        self.assertEqual(decide(s), (("B",), {"A": (), "B": (),
            "C": (("interruption", "required"),)}, (("A", "time", 7),)))

    def test_change_only_one_fact_flips_the_valid_recommendation(self):
        # Fictional phone settings. Numbers are supplied inputs, not benchmarks.
        a = Option("A", 0, 10, False, 2)
        b = Option("B", 0, 5, True, 3)
        c = Option("C", 300, 2, False, 4)
        control = Scenario((a, b, c), 0, 15)
        changed = Scenario((a, Option("B", 0, 5, False, 3), c), 0, 15)
        self.assertEqual(decide(control), (("A",), {"A": (),
            "B": (("interruption", "required"),), "C": (("cost", "over_cap"),)}, ()))
        self.assertEqual(decide(changed), (("B",), {"A": (), "B": (),
            "C": (("cost", "over_cap"),)}, ()))
        # In control the faster B is not feasible, but its 5-minute gap is a
        # factual cost of the restriction if stated as a comparison. The
        # oracle's feasible-only tradeoffs must not call B an available path.
        self.assertEqual(control.options[0].minutes - control.options[1].minutes, 5)

    def test_study_plan_with_precise_budget_and_real_tradeoff(self):
        s = Scenario((Option("X", 235, 30, False, 2), Option("Y", 500, 35, False, 4),
                      Option("Z", 501, 20, False, 9)), 500, 40)
        self.assertEqual(decide(s), (("Y",), {"X": (), "Y": (), "Z": (("cost", "over_cap"),)},
            (("X", "time", 5), ("X", "cost", 265))))

    def test_missing_data_never_guessed(self):
        s = Scenario((Option("A", None, 1, False, 8), Option("B", 0, None, False, 7),
                      Option("C", 0, 1, None, 6)), 0, 1)
        self.assertEqual(decide(s), ((), {"A": (("cost", "unknown"),),
            "B": (("time", "unknown"),), "C": (("interruption", "unknown"),)}, ()))

    def test_unique_winner_only_when_requested_priority_decides(self):
        a, b = Option("A", 0, 5, False, 2), Option("B", 0, 8, False, 2)
        for opts in ((a, b), (b, a)):
            winners, _, tradeoffs = decide(Scenario(opts, 0, 8))
            self.assertEqual(set(winners), {"A", "B"})
            self.assertEqual(tradeoffs, ())

    def test_recommendation_invariant_to_order(self):
        a, b, c = Option("A", 0, 5, False, 2), Option("B", 0, 12, False, 3), Option("C", 0, 8, True, 5)
        self.assertEqual(decide(Scenario((a,b,c),0,15)), decide(Scenario((c,b,a),0,15)))

    def test_no_fake_downside(self):
        s = Scenario((Option("A", 0, 5, False, 3), Option("B", 0, 8, False, 2)), 0, 8)
        self.assertEqual(decide(s), (("A",), {"A": (), "B": ()}, ()))

    def test_wrong_units_or_duplicate_labels_fail_closed(self):
        for opts in ((Option("A", False, 5, False, 1),),
                     (Option("A", 2.35, 5, False, 1),),
                     (Option("A", 1, 5, False, 1), Option("A", 1, 5, False, 1))):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                decide(Scenario(opts, 500, 15))


if __name__ == "__main__":
    unittest.main()
