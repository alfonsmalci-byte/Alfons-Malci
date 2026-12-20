"""Reference oracle for synthetic, explicitly typed EUR cash flows.

Net is signed: inflows minus outflows, in cents. No extraction from prose,
external data, transactions, or assumptions about other costs.
"""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Alternative:
    label: str
    flows: tuple[int, ...]
    fee_cents: int | None
    days: int


@dataclass(frozen=True)
class Outcome:
    net_cents: int | None
    max_fee_cents: int | None
    status: str
    best_possible_net_cents: int


def compare(common, alternatives, max_loss):
    """Choose maximum known net within the loss cap, or require facts.

    One fee per option may be missing, explicitly represented by None. It is
    nonnegative, so a zero fee determines the upper bound, not an estimate.
    Dates are informational; there is no implicit time preference.
    """
    def valid(vals):
        return all(type(c) is int for c in vals)

    if (type(max_loss) is not int or max_loss < 0 or not valid(common)
            or len(alternatives) < 2):
        raise ValueError("invalid scenario")
    rows, elapsed = {}, {}
    for a in alternatives:
        if (type(a.label) is not str or not a.label.strip() or a.label in rows
                or not valid(a.flows) or type(a.days) is not int or a.days < 0
                or (a.fee_cents is not None
                    and (type(a.fee_cents) is not int or a.fee_cents < 0))):
            raise ValueError("invalid option")
        gross = sum(common) + sum(a.flows)
        headroom = gross + max_loss
        net = None if a.fee_cents is None else gross - a.fee_cents
        if net is None:
            status = "impossible" if headroom < 0 else "conditional"
        else:
            status = "eligible" if net >= -max_loss else "over limit"
        rows[a.label] = Outcome(net, headroom if headroom >= 0 else None, status, gross)
        elapsed[a.label] = a.days

    feasible = {label: row.net_cents for label, row in rows.items()
                if row.status == "eligible"}
    best = max(feasible.values(), default=None)
    winners = tuple(sorted(k for k, net in feasible.items() if net == best))
    unresolved = any(row.status == "conditional" and
                     (best is None or row.best_possible_net_cents >= best)
                     for row in rows.values())
    winner = winners[0] if not unresolved and len(winners) == 1 else None
    # Delays relative to other stated options are factual even when the
    # faster option exceeds the cap. Status is kept in rows, not hidden.
    delays = {k: elapsed[winner] - elapsed[k] for k in sorted(rows)
              if winner is not None and elapsed[winner] > elapsed[k]}
    return rows, winner, unresolved, delays


class CashFlowTests(unittest.TestCase):
    def setUp(self):
        self.shared = (-10_000, 11_000, -11_000)
        self.a = Alternative("A", (9_000,), 600, 0)
        self.b = Alternative("B", (10_100,), 1_200, 3)

    def test_refund_and_cost_and_delay(self):
        rows, winner, unknown, delays = compare(self.shared, (self.a, self.b), 1500)
        self.assertEqual((rows["A"].net_cents, rows["A"].status), (-1600, "over limit"))
        self.assertEqual((rows["B"].net_cents, rows["B"].status), (-1100, "eligible"))
        self.assertEqual((winner, unknown, delays), ("B", False, {"A": 3}))

    def test_unknown_fee_and_one_cent_boundary(self):
        b = Alternative("B", (10100,), None, 3)
        rows, winner, unknown, delays = compare(self.shared, (self.a, b), 1500)
        self.assertEqual((rows["B"].net_cents, rows["B"].max_fee_cents,
                          winner, unknown, delays), (None, 1600, None, True, {}))
        for fee, net, winner in ((1600, -1500, "B"), (1601, -1501, None)):
            b = Alternative("B", (10100,), fee, 3)
            rows, choice, _, _ = compare(self.shared, (self.a, b), 1500)
            self.assertEqual((rows["B"].net_cents, choice), (net, winner))

    def test_positive_nets_are_not_flattened(self):
        a, b = Alternative("X", (200,), 50, 0), Alternative("Y", (211,), 60, 0)
        self.assertEqual(compare((), (a, b), 0)[1], "Y")

    def test_partial_refund_does_not_cancel(self):
        full = compare(self.shared, (self.a, self.b), 1500)
        partial = compare((-10000, 11000, -10500), (self.a, self.b), 1500)
        for k in full[0]:
            self.assertEqual(partial[0][k].net_cents - full[0][k].net_cents, 500)

    def test_missing_fee_that_cannot_equal_best_never_blocks(self):
        a = Alternative("X", (100,), 0, 0)
        b = Alternative("Y", (99,), None, 0)
        self.assertEqual(compare((), (b, a), 0)[1:3], ("X", False))

    def test_missing_fee_that_can_tie_and_actual_tie(self):
        a = Alternative("X", (100,), 0, 0)
        b = Alternative("Y", (100,), None, 0)
        self.assertEqual(compare((), (b, a), 0)[1:3], (None, True))
        b = Alternative("Y", (100,), 0, 10)
        self.assertEqual(compare((), (b, a), 0)[1:3], (None, False))

    def test_unreachable_option_and_exact_zero_fee(self):
        a = Alternative("X", (-100,), None, 0)
        b = Alternative("Y", (-101,), None, 0)
        rows, winner, unknown, _ = compare((), (b, a), 100)
        self.assertEqual((rows["X"].max_fee_cents, rows["Y"].status, winner, unknown),
                         (0, "impossible", None, True))

    def test_invalid_units_and_duplicate_labels(self):
        for b in (self.a, Alternative("Y", (1.2,), 0, 0),
                  Alternative("Y", (100,), False, 0), Alternative("Y", (100,), -1, 0)):
            with self.subTest(b=b), self.assertRaises(ValueError):
                compare((), (self.a, b), 0)


if __name__ == "__main__":
    unittest.main()
