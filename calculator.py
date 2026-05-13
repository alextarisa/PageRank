import numpy as np

from settings import PageRankDefaults


class PageRankCalculator:
    def __init__(
        self,
        damping_factor: float = PageRankDefaults.DAMPING_FACTOR,
        epsilon: float = PageRankDefaults.EPSILON,
        max_iterations: int = PageRankDefaults.MAX_ITERATIONS,
    ):
        self.damping_factor = damping_factor
        self.epsilon = epsilon
        self.max_iterations = max_iterations
        self.iterations_run = 0

    def build_stochastic_matrix(self, adjacency_matrix: np.ndarray) -> np.ndarray:
        n = adjacency_matrix.shape[0]
        column_sums = adjacency_matrix.sum(axis=0)

        dangling_nodes = column_sums == 0
        column_sums[dangling_nodes] = 1

        stochastic_matrix = adjacency_matrix / column_sums

        stochastic_matrix[:, dangling_nodes] = 1.0 / n

        return stochastic_matrix

    def build_google_matrix(self, stochastic_matrix: np.ndarray) -> np.ndarray:
        n = stochastic_matrix.shape[0]
        teleportation_matrix = np.full((n, n), 1.0 / n)

        google_matrix = (
            self.damping_factor * stochastic_matrix
            + (1 - self.damping_factor) * teleportation_matrix
        )

        return google_matrix

    def compute(self, adjacency_matrix: np.ndarray) -> np.ndarray:
        n = adjacency_matrix.shape[0]

        stochastic_matrix = self.build_stochastic_matrix(adjacency_matrix.astype(float))
        google_matrix = self.build_google_matrix(stochastic_matrix)

        ranks = np.full(n, 1.0 / n)

        for iteration in range(self.max_iterations):
            new_ranks = google_matrix @ ranks

            delta = np.abs(new_ranks - ranks).max()
            ranks = new_ranks
            self.iterations_run = iteration + 1

            if delta < self.epsilon:
                break

        return ranks
