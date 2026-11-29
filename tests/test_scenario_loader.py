from pathlib import Path
import pytest
import yaml
from cases.scenario_loader import ScenarioLoader
from config.settings import DEFAULT_YAML_SCENARIO
from core.graph_model import SpatialGraphModel


def test_scenario_loader_file_not_found():
    """Memastikan loader melempar FileNotFoundError jika path YAML tidak valid."""
    with pytest.raises(FileNotFoundError):
        ScenarioLoader("invalid/path/non_existent.yaml")


def test_scenario_loader_structure():
    """Memastikan loader membaca metadata, topologi, dan execution_plan dengan benar."""
    loader = ScenarioLoader(DEFAULT_YAML_SCENARIO)

    metadata = loader.get_metadata()
    assert "case_id" in metadata
    assert "title" in metadata

    plan = loader.get_execution_plan()
    assert "start_node" in plan
    assert "goal_node" in plan
    assert "events" in plan
    assert isinstance(plan["events"], list)


def test_build_graph_model_integrity():
    """Memastikan loader berhasil mengonversi YAML menjadi objek SpatialGraphModel."""
    loader = ScenarioLoader(DEFAULT_YAML_SCENARIO)
    model = loader.build_graph_model()

    assert isinstance(model, SpatialGraphModel)
    
    # Audit Node & Edge Count graf Regol: 22 node, 27 ruas x 2 arah = 54 edge
    G = model.nx_graph
    assert len(G.nodes) == 22, f"Diharapkan 22 nodes, tetapi didapat {len(G.nodes)}"
    assert len(G.edges) == 54, f"Diharapkan 54 edges, tetapi didapat {len(G.edges)}"

    # Audit Atribut Spasial & Label Node
    assert G.nodes["A"]["label"] == "Start - Warung Pak Iyus"
    assert "pos" in G.nodes["A"]

    # Bobot tiap edge harus sama dengan rumus: jarak (m) x faktor kepadatan
    with open(DEFAULT_YAML_SCENARIO, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    for e in data["edges"]:
        harapan = round(e["jarak_m"] * e["faktor_kepadatan"], 2)
        assert G[e["from"]][e["to"]]["weight"] == pytest.approx(harapan, abs=0.01), (
            f"Bobot {e['from']}->{e['to']} tidak sesuai rumus jarak x faktor"
        )