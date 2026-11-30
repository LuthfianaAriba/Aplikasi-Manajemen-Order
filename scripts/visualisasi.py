"""Fungsi gambar graf Regol (titik dan garis), dipakai oleh scripts/run_regol.py.

Berisi tata letak node (LAYOUT), pembaca data tambahan dari YAML, dan draw().
Dipisah dari run_regol.py supaya fitur visualisasi berdiri sendiri.
"""

# Tata letak graf (hanya untuk gambar): mengikuti bentuk jaringan jalan, tapi dirapikan
# supaya tidak ada node/label yang saling menumpuk. Silakan ubah angkanya kalau mau.
LAYOUT = {
    "A": (5, 0), "B": (5, 3), "C": (5, 6), "D": (5, 9), "E": (2.5, 12),
    "R": (0, 12), "G": (0, 6.5), "P": (0, 5), "F": (0, 3.6),
    "Q": (1.8, 6.5), "H": (3.4, 6.5),
    "O": (1.6, 3.6), "N": (3.3, 3.6), "M": (1.6, 1.0), "L": (3.3, 1.0),
    "I": (8.5, 0), "S": (8.5, 6.5), "T": (8.5, 8.4), "U": (10.4, 10.0),
    "V": (8.3, 12.0), "K": (6.3, 13.0), "J": (11.8, 6.3),
}


def load_extra(data):
    """Loader repo hanya menyimpan label/pos; ambil 'pixel' dan 'jarak_m' langsung dari YAML."""
    pixel = {n["id"]: tuple(n["pixel"]) for n in data["nodes"]}
    jarak = {(e["from"], e["to"]): e["jarak_m"] for e in data["edges"]}
    faktor = {(e["from"], e["to"]): e["faktor_kepadatan"] for e in data["edges"]}
    return pixel, jarak, faktor


def jarak_total(jarak, path):
    return sum(jarak[(a, b)] for a, b in zip(path, path[1:]))


def draw(title, path, blocked_edge, graph, px, jarak, faktor, out_file, show, background=None, extent=None):
    """Gambar graf. Tanpa `background` = graf murni; dengan `background` = di atas gambar peta."""
    import matplotlib.pyplot as plt
    import matplotlib
    from matplotlib import colors
    from matplotlib.lines import Line2D

    on_map = background is not None
    fig, ax = plt.subplots(figsize=(10, 9) if on_map else (11, 9))
    if on_map:
        ax.imshow(background, extent=extent) if extent else ax.imshow(background)

    # Warna garis mengikuti nilai faktor kepadatan di YAML (otomatis, berapa pun nilainya)
    fvals = sorted(set(faktor.values()))
    norm = colors.Normalize(vmin=fvals[0], vmax=fvals[-1] if fvals[-1] > fvals[0] else fvals[0] + 1)
    cmap = colors.LinearSegmentedColormap.from_list("macet", ["#2e9e4f", "#f08a00", "#d62828"])
    if len(fvals) <= 8:  # sedikit nilai berbeda: sebar warna merata per urutan supaya mudah dibedakan
        color_of = lambda f: cmap(fvals.index(f) / max(len(fvals) - 1, 1))
    else:
        color_of = lambda f: cmap(norm(f))

    drawn = set()
    for u, v in graph.edges():
        key = tuple(sorted((u, v)))
        if key in drawn:
            continue
        drawn.add(key)
        (x1, y1), (x2, y2) = px[u], px[v]
        f = faktor[(u, v)]
        ax.plot([x1, x2], [y1, y2], color=color_of(f), lw=1.4 if on_map else 1.8,
                alpha=0.9 if on_map else 0.75, zorder=2)
        if on_map:
            continue  # di atas peta label jarak dilewati supaya tidak ramai
        lx, ly = (x1 + x2) / 2, (y1 + y2) / 2
        if blocked_edge and key == tuple(sorted(blocked_edge)):
            lx += 0.55  # geser label supaya tidak tertutup tanda X
        ax.text(lx, ly, f"{jarak[(u, v)]}", fontsize=8, ha="center",
                va="center", zorder=4,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

    if path and len(path) > 1:
        for a, b in zip(path, path[1:]):
            (x1, y1), (x2, y2) = px[a], px[b]
            ax.plot([x1, x2], [y1, y2], color="#00e060" if on_map else "#00b050",
                    lw=5 if on_map else 6, alpha=0.9, zorder=3, solid_capstyle="round")

    if blocked_edge:
        (x1, y1), (x2, y2) = px[blocked_edge[0]], px[blocked_edge[1]]
        ax.plot([x1, x2], [y1, y2], color="red", lw=4, ls="--", zorder=5)
        ax.plot([(x1 + x2) / 2], [(y1 + y2) / 2], marker="x", color="red",
                ms=16 if on_map else 18, mew=4, zorder=7)

    for n, (x, y) in px.items():
        color = "#12306b"
        if n == path[0]:
            color = "#1b8f3a"
        elif n == path[-1]:
            color = "#d02020"
        ax.scatter([x], [y], s=300 if on_map else 480, color=color, edgecolor="white",
                   linewidth=1.5, zorder=6)
        ax.text(x, y, n, color="white", ha="center", va="center",
                fontsize=8 if on_map else 10, fontweight="bold", zorder=8)

    legend = [
        Line2D([0], [0], color="#00b050", lw=6, label="Rute terpilih"),
        Line2D([0], [0], color="red", lw=3, ls="--", label="Ruas ditutup (pohon tumbang)"),
    ]
    for f in fvals:
        legend.append(Line2D([0], [0], color=color_of(f), lw=2, label=f"Faktor kepadatan {f:g}"))
    title_legend = "Warna garis = faktor kepadatan" if on_map else "Angka di garis = jarak (m)"
    ax.legend(handles=legend, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=9,
              framealpha=0.95, title=title_legend, title_fontsize=9)
    ax.set_title(title, fontsize=12, fontweight="bold")
    if not on_map:
        ax.set_aspect("equal")
    if extent:  # peta tile: potong ke area node + margin, dan wajib mencantumkan atribusi OSM
        xs = [p[0] for p in px.values()]
        ys = [p[1] for p in px.values()]
        mx, my = (max(xs) - min(xs)) * 0.08, (max(ys) - min(ys)) * 0.08
        ax.set_xlim(min(xs) - mx, max(xs) + mx)
        ax.set_ylim(min(ys) - my, max(ys) + my)
        ax.set_aspect("equal")
        ax.text(0.995, 0.005, "\u00a9 OpenStreetMap contributors", transform=ax.transAxes,
                ha="right", va="bottom", fontsize=7,
                bbox=dict(fc="white", ec="none", alpha=0.8))
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(out_file, dpi=130, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)

