"""Publish a single signed redirect manifest while holding the branch revision lock."""
import json

from psycopg.types.json import Jsonb

from core.errors import DomainError
from domain.branch_registry import require_maintainer
from domain.guide_index import get_section
from domain.markdown_sections import digest
from domain.passage_similarity import corpus_version, rescore
from domain.ranking_jobs import eligible_corpus
from domain.release_register import get_release, lock_draft
from domain.replacement_rules import ensure_target
from domain.retired_links import list_for_release
from domain.substitutions import selected


def _ranked_scores(conn, link, approval):
    """Recover the candidate scores of the ranking job behind the confirmation."""
    job = conn.execute(
        "SELECT kind,status,result FROM jobs WHERE id=%s", (approval["ranking_job"],)
    ).fetchone()
    if job is None or job["kind"] != "rank_handbook_passages" or job["status"] != "succeeded":
        return None
    result = job["result"]
    if not isinstance(result, dict) or result.get("link_code") != link["code"]:
        return None
    candidates = result.get("candidates")
    if not isinstance(candidates, list):
        return None
    scores = {}
    for candidate in candidates:
        if not isinstance(candidate, dict):
            return None
        try:
            scores[int(candidate["section_id"])] = float(candidate["score"])
        except (KeyError, TypeError, ValueError):
            return None
    return scores


def _recheck(conn, link, section, approval, corpus, scores):
    """Re-verify the confirmation against the current corpus at signing time.

    Returns ``(anchor_then, None)`` with the anchor's original ranking score
    when the confirmation still holds, otherwise ``(None, reason)`` describing
    why this retired link must be rolled back.
    """
    anchor_now = scores.get(section["id"])
    ranked = _ranked_scores(conn, link, approval)
    anchor_then = ranked.get(section["id"]) if ranked is not None else None
    if anchor_now is None or anchor_then is None:
        return None, "the confirmed anchor's original ranking scores are incomplete"
    for other in corpus:
        if other["id"] == section["id"]:
            continue
        then = ranked.get(other["id"])
        if then is not None and then >= anchor_then:
            continue  # ranked at least as high back then; the maintainer saw and skipped it
        if scores.get(other["id"], 0.0) >= anchor_now:
            return None, (
                f"passage {other['path']}#{other['fragment']} was absent or scored lower "
                f"in the confirmed ranking but now ties or beats the chosen anchor"
            )
    return anchor_then, None


def publish(conn, release_code, actor):
    release, branch = lock_draft(conn, release_code)
    require_maintainer(branch, actor)
    links = list_for_release(conn, release_code)
    if not links:
        raise DomainError(409, "Release has no registered retired links")
    redirects = []
    corpora = {}
    held_back = []
    for link in links:
        approval = selected(conn, link["code"])
        if approval is None:
            raise DomainError(409, f"Retired link {link['code']} has no maintainer confirmation")
        section = get_section(conn, approval["section_id"])
        ensure_target(conn, release, link, section)
        if approval["confirmed_by"] != branch["maintainer"]:
            raise DomainError(409, "Previously confirmed target must be authorized by the branch maintainer")
        locale = link["locale"]
        if locale not in corpora:
            corpora[locale] = eligible_corpus(conn, release, locale)
        corpus = corpora[locale]
        scores = rescore(link["context"], corpus)
        anchor_then, reason = _recheck(conn, link, section, approval, corpus, scores)
        if reason is not None:
            held_back.append(f"{link['code']}: {reason}")
            continue
        redirects.append({
            "source": link["old_path"] + "#" + link["old_fragment"],
            "target": section["path"] + "#" + section["fragment"],
            "locale": locale, "source_revision": section["source_revision"],
            "document_sha256": section["document_sha256"], "anchor_line": section["confirmed_line"],
            "witness_export": section["export_ref"], "witness_by": section["checked_by"],
            "ranking_job": approval["ranking_job"], "confirmed_by": approval["confirmed_by"],
            "shortlist_score": anchor_then, "score": scores[section["id"]],
        })
    if held_back:
        raise DomainError(
            409, "Manifest signing suspended; re-verify retired links: " + "; ".join(held_back))
    document = {"branch": branch["code"], "version": release["version"], "release": release_code,
                "corpora": [
                    {"locale": locale, "eligible_passages": len(sections),
                     "corpus_sha256": corpus_version(sections)}
                    for locale, sections in sorted(corpora.items())
                ],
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
