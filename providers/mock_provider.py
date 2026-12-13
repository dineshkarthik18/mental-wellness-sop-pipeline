import json
import re

from providers.base_provider import BaseProvider


class MockProvider(BaseProvider):
    """Deterministic offline mock provider requiring no API credentials."""

    def __init__(self):
        self.call_count = 0

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str | None:
        return None

    @property
    def is_external_llm(self) -> bool:
        return False

    @staticmethod
    def _extract_json_block(user_prompt: str, header: str) -> dict | list | None:
        pattern = re.compile(
            rf"{re.escape(header)}\s*\n(.*?)(?=\n[A-Z][A-Z _]+:\s*\n|\nPrepare a response draft|\Z)",
            re.DOTALL,
        )
        match = pattern.search(user_prompt)
        if not match:
            return None
        raw_block = match.group(1).strip()
        try:
            return json.loads(raw_block)
        except json.JSONDecodeError:
            return None

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        self.call_count += 1

        scenario = self._extract_json_block(user_prompt, "SYNTHETIC SCENARIO:")
        assessment = self._extract_json_block(
            user_prompt, "DETERMINISTIC RISK ASSESSMENT:"
        )
        procedures = self._extract_json_block(
            user_prompt, "RETRIEVED DRAFT PROCEDURES:"
        )

        scenario_id = (
            scenario.get("scenario_id", "UNKNOWN")
            if isinstance(scenario, dict)
            else "UNKNOWN"
        )
        setting = (
            scenario.get("setting", "unknown")
            if isinstance(scenario, dict)
            else "unknown"
        )
        risk_level = (
            assessment.get("risk_level", "unknown")
            if isinstance(assessment, dict)
            else "unknown"
        )

        lines = [
            "[MOCK RESPONSE]",
            "This response was generated using the deterministic mock provider.",
            "No external LLM was called.",
            "",
            f"Scenario Context: Synthetic scenario {scenario_id} (setting: {setting}).",
            (
                f"Deterministic Routing Category: {risk_level} "
                "(non-clinical software routing label only)."
            ),
        ]

        if isinstance(procedures, list) and procedures:
            lines.append("Retrieved Draft Procedure Context:")
            for proc in procedures:
                if not isinstance(proc, dict):
                    continue
                proc_id = proc.get("procedure_id", "UNKNOWN")
                title = proc.get("title", "Untitled Draft Procedure")
                lines.append(f"- {proc_id}: {title}")
                for step in proc.get("steps", [])[:3]:
                    lines.append(f"  * {step}")
            lines.append(
                "The supplied procedure is a locally adapted draft and must not "
                "be treated as institution-approved guidance."
            )
        else:
            lines.append(
                "No applicable SOP procedure was retrieved for this routing category."
            )
            lines.append(
                "Because no applicable draft procedure was retrieved, no "
                "operational instructions are provided by this mock draft."
            )

        lines.extend(
            [
                (
                    "Designated qualified human review and approval are required "
                    "before any procedure or draft response is used."
                ),
                (
                    "A qualified human reviewer must evaluate the full context "
                    "and determine the appropriate next steps."
                ),
            ]
        )

        return "\n".join(lines)

    def health_check(self) -> bool:
        return True
