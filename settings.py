class PageRankDefaults:
    DAMPING_FACTOR = 0.85
    EPSILON = 1e-6
    MAX_ITERATIONS = 100


class DampingFactorSlider:
    MIN = 0.5
    MAX = 0.99
    STEP = 0.01


class IterationsSlider:
    MIN = 10
    MAX = 500
    DEFAULT = 100
    STEP = 10


class EpsilonOptions:
    VALUES = [1e-3, 1e-4, 1e-5, 1e-6, 1e-7]
    DEFAULT = 1e-6


class WikipediaDefaults:
    SEED_URL = "https://en.wikipedia.org/wiki/Python_(programming_language)"
    REQUEST_TIMEOUT = 30
    USER_AGENT_VALUE = "Mozilla/5.0 (compatible; PageRankResearch/1.0; +educational)"
    MAX_WORKERS = 10


class DepthSlider:
    MIN = 1
    MAX = 5
    DEFAULT = 1


class PagesSlider:
    MIN = 10
    MAX = 150
    DEFAULT = 30
    STEP = 5
    MAX_LINKS_PER_PAGE = 25


class GraphVisuals:
    HEIGHT = "650px"
    WIDTH = "100%"
    BACKGROUND_COLOR = "#0e1117"
    FONT_COLOR = "white"
    EDGE_COLOR = "#555555"
    COMPONENT_HEIGHT = 670


class GraphLayout:
    SPRING_K = 2.5
    SPRING_ITERATIONS = 80
    SCALE = 900
    SEED = 42


class NodeVisuals:
    SIZE_MIN = 10.0
    SIZE_MAX = 50.0
    SIZE_DEFAULT = 20.0
    LABEL_MAX_LENGTH = 20
    FONT_SIZE = 12


class RankColor:
    RED_MAX = 255
    GREEN_MAX = 180
    BLUE_MAX = 80
    NEUTRAL_T = 0.5
