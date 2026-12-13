import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

_SAFE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,49}$")


class Scenario(BaseModel):
    """Validated synthetic mental-wellness scenario input."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    scenario_id: str = Field(
        min_length=3,
        max_length=50,
    )

    scenario_text: str = Field(
        min_length=10,
        max_length=5000,
    )

    setting: Literal[
        "school",
        "college",
        "workplace",
        "community",
        "unknown",
    ] = "unknown"

    immediate_danger: Literal[
        "yes",
        "no",
        "unknown",
    ] = "unknown"

    synthetic: Literal[True]

    @field_validator("scenario_id")
    @classmethod
    def validate_scenario_id(cls, value: str) -> str:
        if not _SAFE_ID_PATTERN.match(value):
            raise ValueError(
                "scenario_id must start with an alphanumeric character and "
                "contain only letters, digits, '.', '_', or '-' (3-50 chars)."
            )
        return value
