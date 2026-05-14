import json
import math
import sys
from pathlib import Path

import networkx as nx
import streamlit as st
import numpy as np
from pyvis.network import Network
import streamlit.components.v1 as components

sys.path.insert(0, str(Path(__file__).parent))

from calculator import PageRankCalculator
from enums import SourceType
from settings import (
    GraphLayout,
    DampingFactorSlider,
    DepthSlider,
    EpsilonOptions,
    GraphVisuals,
    IterationsSlider,
    NodeVisuals,
    PagesSlider,
    PageRankDefaults,
    RankColor,
    WikipediaDefaults,
)
from sources.wikipedia import WikipediaSource
from sources.obsidian import ObsidianSource

st.set_page_config(page_title="PageRank Visualizer", layout="wide")
st.title("PageRank Visualizer")


def rank_to_color(rank: float, min_rank: float, max_rank: float) -> str:
    if max_rank <= min_rank or math.isclose(max_rank, min_rank):
            t = RankColor.NEUTRAL_T
    else:
        # Normalizacja liniowa
        t = (rank - min_rank) / (max_rank - min_rank)
        t = max(0.0, min(1.0, t))

    t_transformed = math.sqrt(t)

    r = int(RankColor.RGB_MIN[0] + t_transformed * (RankColor.RGB_MAX[0] - RankColor.RGB_MIN[0]))
    g = int(RankColor.RGB_MIN[1] + t_transformed * (RankColor.RGB_MAX[1] - RankColor.RGB_MIN[1]))
    b = int(RankColor.RGB_MIN[2] + t_transformed * (RankColor.RGB_MAX[2] - RankColor.RGB_MIN[2]))
    return f"#{r:02x}{g:02x}{b:02x}"


def rank_to_size(rank: float, min_rank: float, max_rank: float) -> float:
    if max_rank <= min_rank or math.isclose(max_rank, min_rank):
        return NodeVisuals.SIZE_DEFAULT
    log_min = math.log1p(min_rank)
    log_max = math.log1p(max_rank)
    log_current = math.log1p(rank)
    
    t = (log_current - log_min) / (log_max - log_min)
    t = max(0.0, min(1.0, t))
    return NodeVisuals.SIZE_MIN + t * (NodeVisuals.SIZE_MAX - NodeVisuals.SIZE_MIN)


def build_pyvis_graph(nodes: list[str], edges: list[tuple], ranks: np.ndarray) -> Network:
    net = Network(
        height=GraphVisuals.HEIGHT,
        width=GraphVisuals.WIDTH,
        bgcolor=GraphVisuals.BACKGROUND_COLOR,
        font_color=GraphVisuals.FONT_COLOR,
        directed=True,
    )

    G = nx.DiGraph()
    node_index = {node: i for i, node in enumerate(nodes)}
    G.add_nodes_from(range(len(nodes)))
    for source, target in edges:
        if source in node_index and target in node_index:
            G.add_edge(node_index[source], node_index[target])

    positions = nx.spring_layout(
        G,
        k=GraphLayout.SPRING_K,
        iterations=GraphLayout.SPRING_ITERATIONS,
        seed=GraphLayout.SEED,
    )

    min_rank, max_rank = ranks.min(), ranks.max()

    for i, node in enumerate(nodes):
        rank = ranks[i]
        label = node if len(node) <= NodeVisuals.LABEL_MAX_LENGTH else node[:NodeVisuals.LABEL_MAX_LENGTH - 2] + "…"
        x, y = positions.get(i, (0.0, 0.0))
        net.add_node(
            i,
            label=label,
            title=f"{node}\nPageRank: {rank:.6f}",
            color=rank_to_color(rank, min_rank, max_rank),
            size=rank_to_size(rank, min_rank, max_rank),
            font={"size": NodeVisuals.FONT_SIZE},
            x=float(x) * GraphLayout.SCALE,
            y=float(y) * GraphLayout.SCALE
        )

    for source, target in edges:
        if source in node_index and target in node_index:
            net.add_edge(node_index[source], node_index[target], color=GraphVisuals.EDGE_COLOR, arrows="to",  arrowStrikethrough=False, )

    # 1. Definiujemy opcje jako czysty słownik Pythona
    options_dict = {
        "edges": {
            "smooth": False,              
            "color": {
                "color": "#3a3a3a",       
                "highlight": "#5c5c5c"    
            },
            "width": 1   
        },
        "physics": {
        "solver": "barnesHut",
        "barnesHut": {
            "gravitationalConstant": -12000, # Silne odpychanie (Repel force) zapobiegające nachodzeniu
            "centralGravity": 0.05,          # Średnie przyciąganie do środka (Center force)
            "springLength": 150,             # Krótkie sprężyny (Link distance) dla zwartych klastrów
            "springConstant": 0.02,         # Elastyczne sprężyny
            "damping": 0.99              # Płynne wygaszanie ruchu (brak "drżenia" grafu)
        },
        "minVelocity": 0.75,                # Szybkie zatrzymywanie obliczeń po ułożeniu grafu
        "stabilization": {
            "enabled": True,
            "iterations": 1200,             # Wstępne ułożenie przed pokazaniem, aby uniknąć wybuchu na ekranie
            "updateInterval": 25
        }
        }
    }
    
    # 2. Bezpieczna konwersja słownika do poprawnego stringa JSON
    options_json = json.dumps(options_dict)
    
    # 3. Przekazanie idealnie sformatowanego JSON do Pyvis
    net.set_options(options_json)
    return net


with st.sidebar:
    st.header("Parameters")
    if st.button("Rerun", use_container_width=True):
        st.rerun()
    source_type = st.radio("Data source", [SourceType.WIKIPEDIA, SourceType.OBSIDIAN])

    st.divider()
    st.subheader("PageRank settings")
    damping_factor = st.slider(
        "Damping factor (d)", min_value=DampingFactorSlider.MIN, max_value=DampingFactorSlider.MAX,
        value=PageRankDefaults.DAMPING_FACTOR, step=DampingFactorSlider.STEP,
        help="Probability of following a link vs. teleporting to a random page",
    )
    max_iterations = st.slider(
        "Max iterations", min_value=IterationsSlider.MIN, max_value=IterationsSlider.MAX,
        value=IterationsSlider.DEFAULT, step=IterationsSlider.STEP,
    )
    epsilon = st.select_slider(
        "Convergence threshold (ε)", options=EpsilonOptions.VALUES,
        value=EpsilonOptions.DEFAULT, format_func=lambda x: f"{x:.0e}",
    )

    st.divider()

    if source_type == SourceType.WIKIPEDIA:
        st.subheader("Wikipedia settings")
        seed_url = st.text_input("Seed URL", value=WikipediaDefaults.SEED_URL)
        depth = st.slider("Crawl depth", min_value=DepthSlider.MIN, max_value=DepthSlider.MAX, value=DepthSlider.DEFAULT)
        max_pages = st.slider("Max pages", min_value=PagesSlider.MIN, max_value=PagesSlider.MAX, value=PagesSlider.DEFAULT, step=PagesSlider.STEP)
    else:
        st.subheader("Obsidian settings")
        vault_path = st.text_input("Vault folder path", placeholder="C:/Users/you/Documents/MyVault")
        input_tags = st.text_input("Selected tags", value="")

    run_button = st.button("Run PageRank", type="primary", use_container_width=True)


if run_button:
    with st.spinner("Fetching data…"):
        if source_type == SourceType.WIKIPEDIA:
            source = WikipediaSource()
            source.fetch(seed_url, depth=depth, max_pages=max_pages)
        else:
            if not vault_path or not Path(vault_path).is_dir():
                st.error("Vault path does not exist or is not a directory.")
                st.stop()
            selected_tags = [t.strip().lower().replace('#', '') for t in input_tags.split(",") if t.strip()]


            source = ObsidianSource()
            source.nodes = []
            source.edges = []
            source.fetch(vault_path, selected_tags)

    if source.scrape_errors:
        for err in source.scrape_errors:
            st.warning(err)

    if len(source.nodes) < 2:
        st.error("Not enough nodes found.")
        st.stop()

    adjacency_matrix = source.build_adjacency_matrix()
    calculator = PageRankCalculator(damping_factor=damping_factor, epsilon=epsilon, max_iterations=max_iterations)
    ranks = calculator.compute(adjacency_matrix)

    dangling_count = int((adjacency_matrix.sum(axis=0) == 0).sum())
    dangling_pct = dangling_count / len(source.nodes) * 100

    if dangling_pct > 50:
        st.warning(
            f"**{dangling_count}/{len(source.nodes)} nodes ({dangling_pct:.0f}%) are dangling** — "
            f"they have no outgoing links so PageRank spreads uniformly. "
            f"Increase crawl depth for meaningful rank differences."
        )

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Pages", len(source.nodes))
    col2.metric("Links", len(source.edges))
    col3.metric("Dangling", f"{dangling_count} ({dangling_pct:.0f}%)")
    col4.metric("Iterations", calculator.iterations_run)
    col5.metric("Top rank", f"{ranks.max():.4f}")

    st.divider()
    col_graph, col_table = st.columns([2, 1])

    with col_graph:
        st.subheader("Interactive Graph")
        net = build_pyvis_graph(source.nodes, source.edges, ranks)
        components.html(net.generate_html(), height=GraphVisuals.COMPONENT_HEIGHT, scrolling=False)

    with col_table:
        st.subheader("PageRank Rankings")
        ranked = sorted(zip(source.nodes, ranks), key=lambda x: x[1], reverse=True)
        st.dataframe(
            {"Page": [n for n, _ in ranked], "PageRank": [f"{r:.6f}" for _, r in ranked]},
            use_container_width=True,
            height=GraphVisuals.COMPONENT_HEIGHT,
        )

    with st.expander("Algorithm details"):
        st.markdown(f"""
**Formula:** `PR(i) = (1 - d) / N + d × Σ PR(j) / L(j)`

| Parameter | Value |
|-----------|-------|
| Damping factor *d* | `{damping_factor}` |
| Convergence threshold *ε* | `{epsilon:.0e}` |
| Max iterations cap | `{max_iterations}` |
| Iterations run | `{calculator.iterations_run}` |
| Nodes (N) | `{len(source.nodes)}` |
| Edges | `{len(source.edges)}` |
| Dangling nodes | `{dangling_count}` ({dangling_pct:.0f}%) |
| Matrix shape | `{adjacency_matrix.shape[0]} × {adjacency_matrix.shape[1]}` |

**Dangling nodes** have zero outgoing links. Their column in the stochastic matrix is replaced
with uniform `1/N`, so high dangling% pushes all ranks toward `1/N = {1/len(source.nodes):.6f}`.
        """)
