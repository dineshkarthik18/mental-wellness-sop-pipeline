from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class SOPSource(BaseModel):
    """Reference metadata for an authoritative external source document."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_id: str = Field(min_length=3, max_length=100)

    title: str = Field(min_length=3, max_length=300)

    issuing_organization: str = Field(
        min_length=2,
        max_length=200,
    )

    publication_date: date | None = None

    publication_year: int | None = Field(default=None, ge=1900, le=2100)

    jurisdiction: str = Field(
        min_length=2,
        max_length=100,
    )

    provision: str | None = None

    page: str | None = None

    paragraph: str | None = None

    url: HttpUrl

    source_type: Literal[
        "official_external_reference"
    ] = "official_external_reference"

    verification_status: Literal[
        "verified",
        "partially_verified",
        "unverified",
    ] = "partially_verified"

    unverified_fields: list[str] = Field(default_factory=list)

    verification_notes: str | None = None

    @field_validator("source_id")
    @classmethod
    def validate_source_id(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("source_id cannot be blank.")
        return value


class SOPProcedure(BaseModel):
    """Locally adapted draft procedure linked to external reference sources."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    procedure_id: str = Field(min_length=3, max_length=100)

    title: str = Field(min_length=3, max_length=200)

    description: str = Field(min_length=10, max_length=1000)

    procedure_origin: Literal[
        "locally_adapted_draft"
    ] = "locally_adapted_draft"

    approval_status: Literal[
        "draft_unapproved"
    ] = "draft_unapproved"

    applicable_risk_levels: list[
        Literal["low", "moderate", "high", "undetermined"]
    ] = Field(min_length=1)

    steps: list[str] = Field(min_length=1, max_length=20)

    source_ids: list[str] = Field(min_length=1)

    requires_human_approval: Literal[True] = True

    @field_validator("procedure_id")
    @classmethod
    def validate_procedure_id(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("procedure_id cannot be blank.")
        return value

    @field_validator("applicable_risk_levels")
    @classmethod
    def validate_risk_levels(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("applicable_risk_levels must not contain duplicates.")
        return values

    @field_validator("steps")
    @classmethod
    def validate_steps(cls, values: list[str]) -> list[str]:
        cleaned = [step.strip() for step in values]
        if any(not step for step in cleaned):
            raise ValueError("Procedure steps cannot be blank.")
        return cleaned

    @field_validator("source_ids")
    @classmethod
    def validate_source_ids(cls, values: list[str]) -> list[str]:
        cleaned = [sid.strip() for sid in values]
        if any(not sid for sid in cleaned):
            raise ValueError("source_ids cannot contain blank entries.")
        if len(cleaned) != len(set(cleaned)):
            raise ValueError("source_ids must not contain duplicates.")
        return cleaned
