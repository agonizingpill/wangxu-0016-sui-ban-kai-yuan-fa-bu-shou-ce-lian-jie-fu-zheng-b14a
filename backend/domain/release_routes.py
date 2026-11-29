"""Register releases, record their retirement queue, and publish immutable manifests."""
from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import release_manifest, release_register, retired_links
from domain.contracts import ReleaseInput, RetiredLinkInput

router = APIRouter(tags=["发布冻结"])


@router.get("/releases")
def releases(_actor=Depends(allow())):
    with transaction() as conn:
        return {"releases": release_register.list_releases(conn)}


@router.post("/releases", status_code=201)
def register(body: ReleaseInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return release_register.register(conn, body, actor["username"])


@router.get("/releases/{release_code}")
def detail(release_code: str, _actor=Depends(allow())):
    with transaction() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        current = release_register.get_release(conn, release_code)
        return {"release": current, "retired_links": retired_links.list_for_release(conn, release_code)}


@router.post("/releases/{release_code}/retirements", status_code=201)
def retirement(release_code: str, body: RetiredLinkInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return retired_links.record(conn, release_code, body, actor["username"])


@router.post("/releases/{release_code}/manifest", status_code=201)
def finalize(release_code: str, actor=Depends(allow("admin"))):
    with transaction() as conn:
        return release_manifest.publish(conn, release_code, actor["username"])


@router.get("/releases/{release_code}/manifest")
def manifest(release_code: str, _actor=Depends(allow())):
    with transaction() as conn:
        return release_manifest.retrieve(conn, release_code)
