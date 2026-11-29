"""Enforce branch, language, head revision and offline anchor compatibility."""
from core.errors import DomainError
from domain.retired_links import retired_targets


def ensure_target(conn, release, link, section):
    if section["branch"] != release["branch"] or section["locale"] != link["locale"]:
        raise DomainError(409, "Replacement must target the same supported branch and locale")
    if not section["is_current"]:
        raise DomainError(409, "Replacement guide revision has been superseded")
    if (section["path"], section["fragment"]) in retired_targets(conn, release["code"], link["locale"]):
        raise DomainError(409, "A retired link cannot redirect to another retiring target")
    if not section["checked_by"]:
        raise DomainError(409, "Target anchor is missing an offline export attestation")
