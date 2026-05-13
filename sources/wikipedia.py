from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse, unquote

import requests
from bs4 import BeautifulSoup

from enums import WikipediaElement
from settings import DepthSlider, PagesSlider, WikipediaDefaults
from sources.base import GraphDataSource


class WikipediaSource(GraphDataSource):
    def __init__(self):
        super().__init__()
        self._base_url: str = ""

    def _href_to_path(self, href: str) -> str | None:
        if href.startswith("//"):
            href = "https:" + href
        parsed = urlparse(href)
        base_netloc = urlparse(self._base_url).netloc
        if parsed.netloc and parsed.netloc != base_netloc:
            return None
        return parsed.path or href

    def _is_valid_article_path(self, path: str) -> bool:
        if not path.startswith(WikipediaElement.WIKI_PATH_PREFIX.value):
            return False
        page_name = path[len(WikipediaElement.WIKI_PATH_PREFIX.value):]
        return ":" not in page_name

    def _extract_links(self, url: str, session: requests.Session) -> list[str]:
        try:
            response = session.get(
                url,
                timeout=WikipediaDefaults.REQUEST_TIMEOUT,
                headers={"User-Agent": WikipediaDefaults.USER_AGENT_VALUE},
                allow_redirects=True,
            )
            response.raise_for_status()
            response.encoding = "utf-8"

            soup = BeautifulSoup(response.text, WikipediaElement.HTML_PARSER.value)
            content = soup.find(id=WikipediaElement.CONTENT_DIV_ID.value)
            if not content:
                self.scrape_errors.append(
                    f"No content div at: {url} [HTTP {response.status_code}, final: {response.url}]"
                )
                return []

            links = []
            for tag in content.find_all("a", href=True):
                raw = tag["href"].split("#")[0]
                path = self._href_to_path(raw)
                if path and self._is_valid_article_path(path):
                    links.append(urljoin(self._base_url, path))

            return list(dict.fromkeys(links))
        except Exception as e:
            self.scrape_errors.append(f"Request failed for {url}: {type(e).__name__}: {e}")
            return []

    def _url_to_title(self, url: str) -> str:
        path = urlparse(url).path
        return unquote(path).replace(WikipediaElement.WIKI_PATH_PREFIX.value, "").replace("_", " ")

    def fetch(
        self,
        seed_url: str,
        depth: int = DepthSlider.DEFAULT,
        max_pages: int = PagesSlider.DEFAULT,
    ) -> None:
        self.nodes = []
        self.edges = []
        self.scrape_errors = []

        parsed = urlparse(seed_url)
        self._base_url = f"{parsed.scheme}://{parsed.netloc}"

        visited: set[str] = set()
        node_set: set[str] = set()
        seen_edges: set[tuple[str, str]] = set()

        seed_title = self._url_to_title(seed_url)
        self.nodes.append(seed_title)
        node_set.add(seed_title)
        visited.add(seed_url)

        frontier = [seed_url]

        with requests.Session() as session:
            for _ in range(depth):
                if not frontier:
                    break

                next_frontier = []

                with ThreadPoolExecutor(max_workers=WikipediaDefaults.MAX_WORKERS) as executor:
                    future_to_url = {
                        executor.submit(self._extract_links, url, session): url
                        for url in frontier
                    }
                    for future in as_completed(future_to_url):
                        url = future_to_url[future]
                        title = self._url_to_title(url)
                        links = future.result()[:PagesSlider.MAX_LINKS_PER_PAGE]

                        for link in links:
                            link_title = self._url_to_title(link)

                            if link_title not in node_set and len(node_set) < max_pages:
                                self.nodes.append(link_title)
                                node_set.add(link_title)

                            if link_title in node_set and link_title != title:
                                edge = (title, link_title)
                                if edge not in seen_edges:
                                    seen_edges.add(edge)
                                    self.edges.append(edge)

                            if link not in visited and link_title in node_set:
                                visited.add(link)
                                next_frontier.append(link)

                frontier = next_frontier
