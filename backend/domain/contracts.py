"""Typed contracts for the offline handbook release and its supporting evidence."""
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Key = Annotated[str, Field(min_length=2, max_length=48, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]+$")]
Fragment = Annotated[str, Field(min_length=2, max_length=80, pattern=r"^[a-z][a-z0-9-]+$")]
DocPath = Annotated[str, Field(max_length=180, pattern=r"^/guide/(?:[a-z0-9][a-z0-9_-]*/)*[a-z0-9][a-z0-9_-]*\.md$")]
SHA256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Locale(StrEnum):
    ZH_CN = "zh-CN"
    EN = "en"


class ReleaseState(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BranchInput(Payload):
    code: Key
    product: str = Field(min_length=2, max_length=100)
    maintainer: Key


class ReleaseInput(Payload):
    code: Key
    branch: Key
    version: str = Field(pattern=r"^(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)$", max_length=18)


class RetiredLinkInput(Payload):
    code: Key
    locale: Locale
    old_path: DocPath
    old_fragment: Fragment
    context: str = Field(min_length=12, max_length=3500)


class GuideInput(Payload):
    branch: Key
    locale: Locale
    path: DocPath
    source_revision: str = Field(pattern=r"^[0-9a-f]{7,40}$")
    expected_previous_revision: str | None = Field(default=None, pattern=r"^[0-9a-f]{7,40}$")
    markdown: str = Field(min_length=12, max_length=12000)


class AnchorProof(Payload):
    export_ref: Key
    observed_sha256: SHA256
    observed_fragment: Fragment
    observed_line: int = Field(ge=1, le=12000)


class Confirmation(Payload):
    section_id: int = Field(gt=0)
    ranking_job: int = Field(gt=0)
    rationale: str = Field(min_length=10, max_length=500)
