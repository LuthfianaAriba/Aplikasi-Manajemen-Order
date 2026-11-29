import math

import pytest

from algorithms.pathfinding.dstar_lite import DStarLite
from algorithms.pathfinding.static_dijkstra import StaticDijkstra
from cases.scenario_loader import ScenarioLoader
from config.settings import CASES_DIR, SCENARIO_FILE_PATTERNS
from tests.test_scaffolding import SOTAScaffoldingAuditor

REGOL = CASES_DIR / "case_03_pohon_tumbang_regol.yaml"


def _pathfinding_files():
    files = []
    for pattern in SCENARIO_FILE_PATTERNS:
        files.extend(CASES_DIR.glob(pattern))
    out = []
    for f in sorted(set(files)):
        events = ScenarioLoader(f).get_execution_plan().get("events", [])
        if events and all(e.get("type") == "DYNAMIC_EDGE_WEIGHT" for e in events):
            out.append(f)
    return out


def test_dstar_lite_scaffolding_audit():
    assert SOTAScaffoldingAuditor(DStarLite, str(REGOL)).run_full_diagnostic() is True


def test_regol_expected_routes():
    loader = ScenarioLoader(REGOL)
    plan = loader.get_execution_plan()
    solver = DStarLite(loader.build_graph_model())
    path, cost = solver.run(plan["start_node"], plan["goal_node"])
    assert path == ["A", "B", "C", "D", "E"]
    g = loader.build_graph_model().nx_graph
    assert math.isclose(cost, sum(g[a][b]["weight"] for a, b in zip(path, path[1:])))
    e = plan["events"][0]
    path, cost = solver.handle_dynamic_event(
        {"edge": tuple(e["target_edge"]), "new_weight": e["new_weight"],
         "start": plan["start_node"], "goal": plan["goal_node"]}
    )
    assert path == ["A", "B", "N", "O", "F", "P", "G", "R", "E"]
    assert math.isclose(cost, sum(g[a][b]["weight"] for a, b in zip(path, path[1:])))


@pytest.mark.parametrize("yaml_path", _pathfinding_files(), ids=lambda p: p.stem)
def test_dstar_lite_cost_matches_dijkstra(yaml_path):
    """D* Lite harus menghasilkan bobot rute yang sama dengan Dijkstra setelah tiap event."""
    loader = ScenarioLoader(yaml_path)
    plan = loader.get_execution_plan()
    start, goal = plan["start_node"], plan["goal_node"]
    dij = StaticDijkstra(loader.build_graph_model())
    dsl = DStarLite(loader.build_graph_model())

    _, c_d = dij.run(start, goal)
    _, c_s = dsl.run(start, goal)
    assert math.isclose(c_d, c_s)

    for e in plan["events"]:
        data = {"edge": tuple(e["target_edge"]), "new_weight": e["new_weight"],
                "start": start, "goal": goal}
        _, c_d = dij.handle_dynamic_event(dict(data))
        _, c_s = dsl.handle_dynamic_event(dict(data))
        assert math.isclose(c_d, c_s), f"{yaml_path.stem}: Dijkstra {c_d} vs D* Lite {c_s}"
