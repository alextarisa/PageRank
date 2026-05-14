import re
from pathlib import Path

from enums import FileEncoding, FileExtension
from sources.base import GraphDataSource

WIKI_LINK_PATTERN = re.compile(r"\[\[([^\]|#]+?)(?:\|[^\]]+)?\]\]")
MARKDOWN_LINK_PATTERN = re.compile(r"\[([^\]]+)\]\(([^)]+\.md[^)]*)\)")
TAG_PATTERN= re.compile(r'(?<!\S)#([a-zA-Z0-9_\-/]+)')

class ObsidianSource(GraphDataSource):
    def __init__(self):
        super().__init__()

    def _note_name(self, path: Path) -> str:
        return path.stem

    def _resolve_markdown_link(self, raw_target: str) -> str:
        return Path(raw_target).stem

    def _extract_links_and_tags_from_note(self, content: str, all_note_names: set[str]):
        targets = []
        tags = set()

        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                yaml_content = parts[1]
                for line in yaml_content.split('\n'):
                    if line.strip().startswith(('tags:', 'tag:')):
                        # Wyciąga pojedyncze słowa/tagi z linii konfiguracji YAML
                        found_tags = re.findall(r'([a-zA-Z0-9_\-/]+)', line.split(':', 1)[1])
                        for t in found_tags:
                            tags.add(t.lower()) 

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

        for match in TAG_PATTERN.finditer(content):
            tag_value = match.group(1)
            if not tag_value.isdigit():  # Ignoruj czyste liczby np. #2026
                tags.add(tag_value.lower())
        
        return list(dict.fromkeys(targets)), tags

    def fetch(self, vault_path: str, selected_tags=None) -> None:
        self.nodes = []
        self.edges = []

        
        vault = Path(vault_path)
        note_files = list(vault.rglob(FileExtension.MARKDOWN_GLOB))

        all_note_names = {self._note_name(f) for f in note_files}
        all_notes_data = {}
        
        for note_file in note_files:
            source_name = self._note_name(note_file)
            try:
                content = note_file.read_text(encoding=FileEncoding.UTF8)
            except Exception:
                continue

            linked_targets, tags = self._extract_links_and_tags_from_note(content, all_note_names)
            all_notes_data[source_name] = {'links': linked_targets, 'tags': tags}

                
           
        if selected_tags:
            tags_set = set(selected_tags)

            valid_nodes = [
                note for note, data in all_notes_data.items() 
                if tags_set.intersection(data["tags"])
            ]
        else:
            valid_nodes = list(all_notes_data.keys())
        

        self.nodes = valid_nodes

        for source_node in self.nodes:
            for target_node in all_notes_data[source_node]["links"]:
                if target_node in self.nodes:
                    self.edges.append((source_node, target_node))
