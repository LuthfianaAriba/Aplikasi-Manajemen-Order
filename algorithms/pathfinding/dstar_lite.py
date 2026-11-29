"""D* Lite (Koenig & Likhachev, 2002) - algoritma pathfinding SOTA/advance.

Beda dengan StaticDijkstra yang menghitung ulang SELURUH rute dari nol setiap ada
event, D* Lite menyimpan hasil pencarian sebelumnya (g dan rhs) dan hanya
memperbaiki simpul yang terpengaruh perubahan bobot edge (incremental repair).

Pencarian berjalan MUNDUR dari goal ke start, sehingga ketika sebuah edge (u, v)
berubah bobotnya, cukup simpul u yang perlu di-update.
Heuristik h = 0 (aman dan konsisten untuk bobot apa pun).
"""
import heapq
import math

from algorithms.pathfinding.static_dijkstra import StaticDijkstra
from algorithms.registry import AlgorithmRegistry

INF = float("inf")


class DStarLite(StaticDijkstra):

    SUPPORTED_EVENT_TYPES = frozenset({"DYNAMIC_EDGE_WEIGHT"})

    def __init__(self, graph_model):
        super().__init__(graph_model)
        self.g = {}
        self.rhs = {}
        self.U = {}       # simpul inkonsisten -> key terbaru (untuk lazy deletion)
        self._heap = []   # heap berisi (k1, k2, node)
        self.km = 0.0
        self.start = None
        self.goal = None
        self.expansions = 0           # total simpul yang diproses (kumulatif)
        self.last_expansions = 0      # simpul yang diproses pada fase terakhir

    # ------------------------------------------------------------------ util
    def _cost(self, u, v):
        return self.graph[u][v].get("weight", 1)

    def _key(self, s):
        m = min(self.g[s], self.rhs[s])
        return (m + self.km, m)  # h(start, s) = 0

    def _push(self, s):
        key = self._key(s)
        self.U[s] = key
        heapq.heappush(self._heap, (key[0], key[1], s))

    def _top(self):
        while self._heap:
            k1, k2, s = self._heap[0]
            if s in self.U and self.U[s] == (k1, k2):
                return (k1, k2), s
            heapq.heappop(self._heap)  # entri basi
        return (INF, INF), None

    def _update_vertex(self, u):
        if u != self.goal:
            self.rhs[u] = min(
                (self._cost(u, s) + self.g[s] for s in self.graph.successors(u)),
                default=INF,
            )
        self.U.pop(u, None)
        if not math.isclose(self.g[u], self.rhs[u]) and self.g[u] != self.rhs[u]:
            self._push(u)

    # -------------------------------------------------------- inti algoritma
    def _compute_shortest_path(self):
        expanded = 0
        while True:
            top_key, u = self._top()
            if u is None:
                break
            start_key = self._key(self.start)
            if not (top_key < start_key or self.rhs[self.start] != self.g[self.start]):
                break

            k_new = self._key(u)
            if top_key < k_new:
                self._push(u)  # key sudah usang -> masukkan lagi dengan key baru
                continue

            expanded += 1
            self.expansions += 1
            if self.g[u] > self.rhs[u]:
                # overconsistent: g turun menjadi rhs
                self.g[u] = self.rhs[u]
                self.U.pop(u, None)
                for p in self.graph.predecessors(u):
                    self._update_vertex(p)
                kind = "OVERCONSISTENT"
            else:
                # underconsistent: g dibuat tak hingga lalu perbaiki u dan pendahulunya
                self.g[u] = INF
                self._update_vertex(u)
                for p in self.graph.predecessors(u):
                    self._update_vertex(p)
                kind = "UNDERCONSISTENT"

            self.log_step(
                event_type="EXPAND_NODE",
                state_mutations={
                    "node": u,
                    "kind": kind,
                    "g": self.g[u],
                    "rhs": self.rhs[u],
                    "start_g": self.g[self.start],
                    "start_rhs": self.rhs[self.start],
                    "queue_size": len(self.U),
                },
            )
        self.last_expansions = expanded

    def _extract_path(self):
        if self.g[self.start] == INF:
            return [], INF
        path, cur, guard = [self.start], self.start, len(self.graph) + 1
        while cur != self.goal and guard > 0:
            guard -= 1
            nxt = min(
                self.graph.successors(cur),
                key=lambda s: self._cost(cur, s) + self.g[s],
            )
            path.append(nxt)
            cur = nxt
        return path, self.g[self.start]

    # --------------------------------------------------------------- publik
    def run(self, start_node, goal_node):
        self.start, self.goal = start_node, goal_node
        self.g = {n: INF for n in self.graph.nodes}
        self.rhs = {n: INF for n in self.graph.nodes}
        self.U, self._heap, self.km = {}, [], 0.0
        self.rhs[goal_node] = 0
        self._push(goal_node)

        self.log_step(
            event_type="INITIALIZATION",
            state_mutations={"start_node": start_node, "goal_node": goal_node},
        )
        self._compute_shortest_path()
        path, cost = self._extract_path()
        self.log_step(
            event_type="PATH_FOUND",
            state_mutations={"active_path": path, "total_cost": cost,
                             "expanded_nodes": self.last_expansions},
        )
        return path, cost

    def handle_dynamic_event(self, event_data):
        u, v = event_data["edge"]
        new_weight = event_data["new_weight"]
        old_weight = self._cost(u, v)
        self.graph[u][v]["weight"] = new_weight

        self.log_step(
            event_type="UPDATE_WEIGHT_EVENT",
            state_mutations={"target_edge": [u, v], "old_weight": old_weight,
                             "new_weight": new_weight},
        )
        # Hanya simpul u (pendahulu edge) yang rhs-nya berubah -> perbaikan lokal
        self._update_vertex(u)
        self._compute_shortest_path()
        path, cost = self._extract_path()
        self.log_step(
            event_type="PATH_FOUND",
            state_mutations={"active_path": path, "total_cost": cost,
                             "expanded_nodes": self.last_expansions},
        )
        return path, cost


AlgorithmRegistry.register("dstar_lite", DStarLite)
AlgorithmRegistry.register_alias("pathfinding_sota", "dstar_lite")
