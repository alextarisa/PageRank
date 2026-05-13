from enum import Enum


class SourceType(str, Enum):
    WIKIPEDIA = "Wikipedia"
    OBSIDIAN = "Obsidian"


class WikipediaElement(str, Enum):
    CONTENT_DIV_ID = "mw-content-text"
    HTML_PARSER = "html.parser"
    WIKI_PATH_PREFIX = "/wiki/"



class FileExtension(str, Enum):
    MARKDOWN_GLOB = "*.md"


class FileEncoding(str, Enum):
    UTF8 = "utf-8"
