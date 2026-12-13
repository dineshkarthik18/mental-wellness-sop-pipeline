from typing import Any

from schemas.scenario import Scenario


class IntakeAgent:
    """Validate incoming synthetic scenario payloads before routing."""

    def validate_scenario(self, data: dict[str, Any]) -> Scenario:
        """Validate and normalize an incoming synthetic scenario dictionary."""
        if not isinstance(data, dict):
            raise TypeError(
                "Scenario payload must be a JSON object (dictionary)."
            )

        if data.get("synthetic") is not True:
            raise ValueError(
                "Only synthetic scenarios with 'synthetic: true' are permitted."
            )

        return Scenario.model_validate(data)

    def process(self, data: dict[str, Any]) -> Scenario:
        return self.validate_scenario(data)
