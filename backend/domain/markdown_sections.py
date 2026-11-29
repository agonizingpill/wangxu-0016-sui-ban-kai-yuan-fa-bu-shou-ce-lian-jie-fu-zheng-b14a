"""Parse explicitly marked Markdown anchors from an offline export."""
from hashlib import sha256
import re

from core.errors import DomainError

HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$")
ANCHOR = re.compile(r"^(.+?)\s+\{#([a-z][a-z0-9-]{1,79})\}$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def digest(value):
    return sha256(value.encode("utf-8")).hexdigest()


def normalize(markdown):
    return markdown.replace("\r\n", "\n").replace("\r", "\n")


def extract(markdown):
    sections = []
    seen = set()
    fence = None
    current = None
    body = []

    def finish():
        if current is None:
            return
        passage = "\n".join(body).strip()
        if len(passage) < 12:
            raise DomainError(422, f"Guide anchor {current['fragment']} needs migration context")
        sections.append({**current, "passage": passage, "passage_sha256": digest(passage)})

    for line_number, line in enumerate(markdown.splitlines(), 1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        heading = HEADING.match(line)
        if heading:
            finish()
            body = []
            current = None
            anchor = ANCHOR.match(heading[1])
            if anchor:
                title, fragment = anchor.groups()
                if fragment in seen:
                    raise DomainError(422, f"Duplicate guide anchor {fragment}")
                seen.add(fragment)
                current = {"fragment": fragment, "heading": title.strip(), "line_number": line_number}
        elif current:
            body.append(line)
    finish()
    if fence:
        raise DomainError(422, "Guide export has an unclosed code fence")
    if not sections:
        raise DomainError(422, "Guide export needs at least one explicit Markdown anchor")
    return sections
