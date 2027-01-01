"""Check all small assignments, then replay the independent SQLite join on request."""

from fractions import Fraction as F
import json
from pathlib import Path
import sqlite3
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from archive_pairs import JUDGES, NAMES, FILES, load, aligned
from pairs import calc, choose, compare, complete, decisions, pair_histogram
from order import order_control, verify

ONLINE = "--online" in sys.argv
if ONLINE:
    sys.argv.remove("--online")
R = json.loads((HERE / "summary.json").read_text())
D = json.loads((HERE / "frequencies.json").read_text())
O = json.loads((HERE / "order.json").read_text())


def pack(v):
    if len(v) < 2:
        return {0}
    values = set()
    if len(v) % 2:
        values |= pack(v[1:])
    for j in range(1, len(v)):
        remaining = v[1:j] + v[j + 1 :]
        values |= {v[0] * v[j] + x for x in pack(remaining)}
    return values


def fabricated():
    files = {"human_label.json": []}
    for n in range(300):
        files["human_label.json"].append(
            {
                "task_id": str(n),
                "confirmed_task": str(n),
                **{agent + "_human_label": "1" for agent in NAMES},
            }
        )
    for folder in JUDGES:
        for model in FILES:
            files[folder + "/" + model] = [(str(n), str(n), 1) for n in range(300)]
    return files


def sql(files):
    """Join source IDs and task wording, enumerate actual pairs, compare exact totals."""
    db = sqlite3.connect(":memory:")
    db.execute("create table human(task, wording, agent, score, primary key (task,agent))")
    db.executemany(
        "insert into human values(?,?,?,?)",
        (
            (r["task_id"], r["confirmed_task"], i, r[name + "_human_label"])
            for r in files["human_label.json"]
            for i, name in enumerate(NAMES)
        ),
    )
    for table, folder in zip(("a", "b"), JUDGES):
        db.execute(f"create table {table}(task, wording, agent, score, primary key(task,agent))")
        db.executemany(
            f"insert into {table} values(?,?,?,?)",
            (
                (x, y, i, z)
                for i, name in enumerate(FILES)
                for x, y, z in files[folder + "/" + name]
            ),
        )
    db.execute("""create view joined as select task,agent,human.score='1' h, a.score x,b.score y
      from human join a using(task,wording,agent) join b using(task,wording,agent)
      where human.score in ('0','1')""")
    db.execute(
        """create table allowed as select task from joined group by task having count(*)=6"""
    )
    db.execute("""create table pairs as select l.task task,
      l.h*r.h ok, l.x*r.x o4, l.y*r.y gpt4o, l.y+r.y pref
      from joined l join joined r on l.task=r.task and l.agent<r.agent""")
    db.execute("create index by_task on pairs(task)")
    data = {}
    for sample, subset in [("complete", "task in (select task from allowed)"), ("all_common", "1")]:
        for tag, policy in [("o4", "o4"), ("gpt4o", "gpt4o"), ("both", "o4*gpt4o")]:
            per_task = db.execute(f"""select count(*),sum(ok) from pairs
                           where {subset} and {policy}=1 group by task""").fetchall()
            data[sample + "_" + tag] = dict(
                machine_yes=len(per_task),
                total_pairs=sum(n for n, k in per_task),
                good_pairs=sum(k for n, k in per_task),
                every_pair=sum(n == k for n, k in per_task),
                none_survive=sum(k == 0 for n, k in per_task),
                some_not_all=sum(0 < k < n for n, k in per_task),
                mean_surviving_tasks=str(sum(F(k, n) for n, k in per_task)),
            )
    selected = db.execute("""select count(*),sum(ok) from pairs p join allowed using(task)
              where o4=1 and pref=(select max(pref) from pairs q where p.task=q.task and o4=1)
              group by task""").fetchall()
    db.close()
    return data, sum(F(k, n) for n, k in selected)


class Tests(unittest.TestCase):
    def test_unreused_slots(self):
        for n in range(2, 7):
            for k in range(n + 1):
                values = pack([1] * k + [0] * (n - k))
                record = calc([[n, n, k, k, 1]])
                self.assertEqual(
                    (min(values), max(values)), (record["min_disjoint"], record["max_disjoint"])
                )

    def test_impossible_overlaps(self):
        for rec in [[4, 3, 3, 1, 2], [4, 2, 3, 3, 1], [5, 2, 2, 0, True], [5, 1, 0, 0, 0]]:
            with self.assertRaises(ValueError):
                calc([rec])

    def test_two_successes_can_be_different(self):
        r = calc([[6, 2, 2, 1, 1]])
        self.assertEqual((r["both_qualify"], r["some_pair"]), (1, 0))

    def test_uniform_tie(self):
        task = [(1, 1, 1), (1, 1, 0), (0, 1, 0)]
        out = choose(task, [(0, 1), (0, 2), (1, 2)], lambda p: sum(task[i][2] for i in p))
        self.assertEqual(out, F(1, 2))

    def test_join_fails_closed(self):
        f = fabricated()
        self.assertEqual(len(complete(aligned(f))), 300)
        key = JUDGES[0] + "/" + FILES[0]
        for bad in [
            ("0", "wrong wording", 1),
            ("missing", "1", 1),
            ("0", "0", True),
            ("1", "1", 1),
        ]:
            f[key][0] = bad
            with self.assertRaises(ValueError):
                aligned(f)
        f[key].pop(0)
        self.assertEqual(len(complete(aligned(f))), 299)
        f["human_label.json"][1][NAMES[1] + "_human_label"] = "2"
        self.assertEqual(len(complete(aligned(f))), 298)

    def test_empty_fallback_or_no_qualifying_pair(self):
        from pairs import compute
        out = compute(aligned(fabricated()))["comparisons"]
        self.assertEqual(out["fallback"], {"tasks": 0, "rate": None})
        self.assertEqual(out["all"]["veto"]["tasks"], 300)
        self.assertEqual(out["consensus"]["tie_break"]["percent"], 100)
        r = calc([[5, 1, 0, 0, 1]])
        self.assertEqual(set(r), set(calc([[5, 2, 2, 2, 1]])))
        self.assertEqual(r["some_pair"], 0)
        self.assertEqual(r["total_pairs"], 0)
        self.assertIsNone(r["equal_tasks"])
        self.assertIsNone(r["equal_pairs"])
        self.assertEqual(r["all_tasks"]["percent"], 0)
        self.assertEqual(compare([])["all"], {"tasks": 0, "rate": None})
        with self.assertRaises(ValueError):
            calc([])

    def test_grouped(self):
        self.assertEqual(R["policies"], {k: calc(h) for k, h in D["histograms"].items()})
        self.assertEqual(compare(D["tallies"]), R["comparisons"])
        self.assertEqual(len(D["histograms"]), 27)
        verify(O, R)
        self.assertEqual(R["policies"]["complete_o4"]["some_pair"], 134)
        self.assertEqual(R["comparisons"]["all"]["other_fold"]["tasks"], 125)

    def test_every_human_success_rate_matches_source(self):
        self.assertEqual(
            [round(R["agreement"][k]["available_human_passes"] / 3, 1) for k in NAMES],
            [30.7, 28.0, 30.0, 29.0, 56.3, 61.3],
        )

    @unittest.skipUnless(ONLINE, "Use --online for the independent SQL join")
    def test_raw(self):
        f = load()
        actual, tie = sql(f)
        for k, d in actual.items():
            self.assertEqual({key: R["policies"][k][key] for key in d}, d)
        self.assertEqual(tie, F(R["comparisons"]["all"]["tie_break"]["exact"]) * 155)
        t = complete(aligned(f))
        self.assertEqual(order_control(t), O)
        self.assertEqual(compare(decisions(t)), R["comparisons"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
