from fcs.lab import contract, lock


def test_dotted_keys_with_dots_inside():
    rep = {"designs": {"planner": {"cloud_cost": {"mean": 3.0}}}, "x": {"a.b": 1}}
    assert contract.get(rep, "designs.planner.cloud_cost.mean") == 3.0
    assert contract.get(rep, "x.a.b") == 1


def test_ratio_claims():
    rep = {"a": 2.0, "b": 4.0}
    res = contract.evaluate(rep, {"checks": [{"id": "r", "owner": "o", "claim": "c", "metric": "a", "ratio_to": "b",
                                              "op": "le", "value": 0.5}]})
    assert res[0]["passed"] and res[0]["value"] == 0.5


def test_lock_covers_world_designs_and_claims():
    names = {p.name for p in lock.decision_files()}
    expected = {"world.yml", "lab.yml", "evals.yml", "sim.py", "matchmaking.py", "model.py", "store.py", "study.py"}
    assert expected <= names
    assert "report.py" not in names and "cli.py" not in names and "app.py" not in names
