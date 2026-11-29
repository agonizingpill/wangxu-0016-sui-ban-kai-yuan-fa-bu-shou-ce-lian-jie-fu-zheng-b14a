"""Publish a single signed redirect manifest while holding the branch revision lock."""
import json

from psycopg.types.json import Jsonb

from core.errors import DomainError
from domain.branch_registry import require_maintainer
from domain.guide_index import get_section
from domain.markdown_sections import digest
from domain.release_register import get_release, lock_draft
from domain.replacement_rules import ensure_target
from domain.retired_links import list_for_release
from domain.substitutions import selected


def publish(conn, release_code, actor):
    release, branch = lock_draft(conn, release_code)
    require_maintainer(branch, actor)
    links = list_for_release(conn, release_code)
    if not links:
        raise DomainError(409, "Release has no registered retired links")
    redirects = []
    for link in links:
        approval = selected(conn, link["code"])
        if approval is None:
            raise DomainError(409, f"Retired link {link['code']} has no maintainer confirmation")
        section = get_section(conn, approval["section_id"])
        ensure_target(conn, release, link, section)
        if approval["confirmed_by"] != branch["maintainer"]:
            raise DomainError(409, "Previously confirmed target must be authorized by the branch maintainer")
        redirects.append({
            "source": link["old_path"] + "#" + link["old_fragment"],
            "target": section["path"] + "#" + section["fragment"],
            "locale": link["locale"], "source_revision": section["source_revision"],
            "document_sha256": section["document_sha256"], "anchor_line": section["confirmed_line"],
            "witness_export": section["export_ref"], "witness_by": section["checked_by"],
            "ranking_job": approval["ranking_job"], "confirmed_by": approval["confirmed_by"],
        })
    document = {"branch": branch["code"], "version": release["version"], "release": release_code,
                "redirects": redirects}
    checksum = digest(json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return conn.execute(
        """
        INSERT INTO release_manifests(release_code,contents,sha256,signed_by)
        VALUES (%s,%s,%s,%s) RETURNING *
        """, (release_code, Jsonb(document), checksum, actor),
    ).fetchone()


def retrieve(conn, release_code):
    get_release(conn, release_code)
    result = conn.execute("SELECT * FROM release_manifests WHERE release_code=%s", (release_code,)).fetchone()
    if result is None:
        raise DomainError(404, "This draft has no published manifest")
    return result
