import re
from pathlib import Path

from enums import FileEncoding, FileExtension
from sources.base import GraphDataSource

WIKI_LINK_PATTERN = re.compile(r"\[\[([^\]|#]+?)(?:\|[^\]]+)?\]\]")
MARKDOWN_LINK_PATTERN = re.compile(r"\[([^\]]+)\]\(([^)]+\.md[^)]*)\)")


class ObsidianSource(GraphDataSource):
    def __init__(self):
        super().__init__()

    def _note_name(self, path: Path) -> str:
        return path.stem

    def _resolve_markdown_link(self, raw_target: str) -> str:
        return Path(raw_target).stem

    def _extract_links_from_note(self, content: str, all_note_names: set[str]) -> list[str]:
        targets = []

        for match in WIKI_LINK_PATTERN.finditer(content):
            target = match.group(1).strip()
            target_stem = Path(target).stem
            if target_stem in all_note_names:
                targets.append(target_stem)

        for match in MARKDOWN_LINK_PATTERN.finditer(content):
            raw_target = match.group(2).strip()
            target_stem = self._resolve_markdown_link(raw_target)
            if target_stem in all_note_names:
                targets.append(target_stem)

        return list(dict.fromkeys(targets))

    def fetch(self, vault_path: str) -> None:
        self.nodes = []
        self.edges = []

        vault = Path(vault_path)
        note_files = list(vault.rglob(FileExtension.MARKDOWN_GLOB))

        all_note_names = {self._note_name(f) for f in note_files}
        self.nodes = sorted(all_note_names)

        for note_file in note_files:
            source_name = self._note_name(note_file)
            try:
                content = note_file.read_text(encoding=FileEncoding.UTF8)
            except Exception:
                continue

            linked_targets = self._extract_links_from_note(content, all_note_names)
            for target in linked_targets:
                if target != source_name:
                    self.edges.append((source_name, target))
