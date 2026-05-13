from abc import ABC, abstractmethod

import numpy as np


class GraphDataSource(ABC):
    def __init__(self):
        self.nodes: list[str] = []
        self.edges: list[tuple[str, str]] = []
        self.scrape_errors: list[str] = []

    @abstractmethod
    def fetch(self, *args, **kwargs) -> None:
        pass

    def build_adjacency_matrix(self) -> np.ndarray:
        n = len(self.nodes)
        node_index = {node: i for i, node in enumerate(self.nodes)}
        matrix = np.zeros((n, n), dtype=float)

        for source, target in self.edges:
            if source in node_index and target in node_index:
                matrix[node_index[target]][node_index[source]] = 1.0

        return matrix
