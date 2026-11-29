"""Manage branch registration, offline guide exports and anchor attestations."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import anchor_attestations, branch_registry, guide_index
from domain.contracts import AnchorProof, BranchInput, GuideInput, Locale

router = APIRouter(tags=["离线手册目录"])


@router.post("/branches", status_code=201)
def new_branch(body: BranchInput, _actor=Depends(allow("admin"))):
    with transaction() as conn:
        return branch_registry.register(conn, body)


@router.get("/branches/{branch}/passages")
def passages(branch: str, locale: Locale, _actor=Depends(allow())):
    with transaction() as conn:
        branch_registry.find_branch(conn, branch)
        return {"passages": guide_index.current_sections(conn, branch, locale)}


@router.post("/guide-exports", status_code=201)
def guide_export(body: GuideInput, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return guide_index.install(conn, body)


@router.post("/passages/{section_id}/attestations", status_code=201)
def attest(section_id: int, body: AnchorProof, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return anchor_attestations.attest(conn, section_id, body, actor["username"])
