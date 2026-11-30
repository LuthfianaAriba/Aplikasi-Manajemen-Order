import networkx as nx
import pytest
from algorithms.pathfinding.static_dijkstra import StaticDijkstra
from cases.scenario_loader import ScenarioLoader
from config.settings import DEFAULT_YAML_SCENARIO


@pytest.fixture
def loaded_scenario():
    """Fixture untuk menyiapkan model graf dan execution plan dari YAML."""
    loader = ScenarioLoader(DEFAULT_YAML_SCENARIO)
    model = loader.build_graph_model()
    plan = loader.get_execution_plan()
    return model, plan


def _path_cost(graph, path):
    return sum(graph[a][b]["weight"] for a, b in zip(path, path[1:]))


def test_dijkstra_initial_run(loaded_scenario):
    """Memastikan Dijkstra menemukan rute terpendek awal A-B-C-D-E, bobot = jumlah bobot edge di YAML."""
    model, plan = loaded_scenario
    solver = StaticDijkstra(model)

    start = plan["start_node"]
    goal = plan["goal_node"]

    path, cost = solver.run(start, goal)

    # Rute normal lewat jalur utama; bobot dicek terhadap YAML dan terhadap networkx
    # (tidak ditulis sebagai angka tetap, supaya tes tidak patah kalau bobot diperbarui).
    assert path == ["A", "B", "C", "D", "E"], f"Rute awal salah: {path}"
    assert cost == pytest.approx(_path_cost(model.nx_graph, path))
    assert cost == pytest.approx(
        nx.dijkstra_path_length(model.nx_graph, start, goal, weight="weight")
    )


def test_dijkstra_dynamic_event_rerouting(loaded_scenario):
    """Memastikan Dijkstra berhasil menghitung ulang rute memutar A-B-N-O-F-P-G-R-E pasca event, dengan bobot sama seperti networkx."""
    model, plan = loaded_scenario
    solver = StaticDijkstra(model)

    start = plan["start_node"]
    goal = plan["goal_node"]

    # Run Phase 1
    solver.run(start, goal)

    # Run Phase 2 (Injeksi event pohon tumbang di edge B -> C)
    event = plan["events"][0]
    event_data = {
        "edge": tuple(event["target_edge"]),
        "new_weight": event["new_weight"],
        "start": start,
        "goal": goal,
    }

    new_path, new_cost = solver.handle_dynamic_event(event_data)

    # Pasca event: edge B->C ditutup, rute memutar lewat jalur barat (G-R).
    assert new_path == ["A", "B", "N", "O", "F", "P", "G", "R", "E"], f"Rute baru salah: {new_path}"

    # Pembanding independen: graf segar dengan edge B->C ditutup, dihitung networkx.
    ref = ScenarioLoader(DEFAULT_YAML_SCENARIO).build_graph_model().nx_graph
    u, v = event["target_edge"]
    ref[u][v]["weight"] = event["new_weight"]
    assert new_cost == pytest.approx(nx.dijkstra_path_length(ref, start, goal, weight="weight"))
    assert new_cost == pytest.approx(_path_cost(ref, new_path))


def test_dijkstra_tracing_logs(loaded_scenario):
    """Memastikan logging kuantitatif (step count & delta logs) terekam secara otomatis."""
    model, plan = loaded_scenario
    solver = StaticDijkstra(model)

    solver.run(plan["start_node"], plan["goal_node"])

    assert solver.step_count > 0, "Step count tidak bertambah"
    assert len(solver.delta_logs) > 0, "Delta logs kosong"
    
    # Audit struktur log pertama
    first_log = solver.delta_logs[0]
    assert "step" in first_log
    assert "event_type" in first_log
    assert "mutations" in first_log
    assert first_log["event_type"] == "INITIALIZATION"

def test_dijkstra_expansion_counter(loaded_scenario):
    """Penghitung ekspansi simpul: dipakai membandingkan Dijkstra dengan D* Lite dalam satuan yang sama."""
    model, plan = loaded_scenario
    solver = StaticDijkstra(model)
    n_nodes = len(model.nx_graph.nodes)

    solver.run(plan["start_node"], plan["goal_node"])
    awal = solver.last_expansions
    assert 0 < awal <= n_nodes, f"Ekspansi awal tidak masuk akal: {awal}"
    assert solver.expansions == awal

    event = plan["events"][0]
    solver.handle_dynamic_event({
        "edge": tuple(event["target_edge"]), "new_weight": event["new_weight"],
        "start": plan["start_node"], "goal": plan["goal_node"],
    })
    # Dijkstra mencari ulang dari nol: ekspansi bersifat kumulatif, last_expansions hanya fase terakhir.
    assert 0 < solver.last_expansions <= n_nodes
    assert solver.expansions == awal + solver.last_expansions

    # Angka di log PATH_FOUND terakhir harus sama dengan penghitungnya.
    found = [log for log in solver.delta_logs if log["event_type"] == "PATH_FOUND"][-1]
    assert found["mutations"]["expanded_nodes"] == solver.last_expansions
