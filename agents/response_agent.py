import json

from providers.base_provider import BaseProvider
from schemas.assessment import RiskAssessment
from schemas.scenario import Scenario
from schemas.sop import SOPProcedure


class ResponseGenerationAgent:
    """Draft response text from validated scenario, routing, and SOP context."""

    def __init__(self, provider: BaseProvider):
        self.provider = provider

    def build_prompts(
        self,
        scenario: Scenario,
        assessment: RiskAssessment,
        procedures: list[SOPProcedure],
    ) -> tuple[str, str]:
        system_prompt = (
            "You are a response drafting component in a controlled "
            "mental-wellness SOP pipeline.\n\n"
            "Rules:\n"
            "1. You are not a therapist, doctor, or emergency service.\n"
            "2. Never diagnose a person or declare them safe.\n"
            "3. Use only the procedures supplied in the input.\n"
            "4. Treat every supplied procedure as a locally adapted draft unless "
            "its approval status is independently verified.\n"
            "5. Never invent legal requirements, helpline numbers, institutional "
            "policies, or emergency/operational instructions.\n"
            "6. Use empathetic, clear, and non-judgmental language.\n"
            "7. Never suggest that human review is unnecessary.\n"
            "8. High or undetermined routing always requires qualified human review.\n"
            "9. If no applicable procedure is supplied, clearly state that no "
            "applicable procedure was retrieved.\n"
            "10. Generate a draft for qualified human review only.\n"
            "11. Do not claim that a procedure is institution-approved."
        )

        procedure_details = [
            {
                "procedure_id": procedure.procedure_id,
                "title": procedure.title,
                "description": procedure.description,
                "procedure_origin": procedure.procedure_origin,
                "approval_status": procedure.approval_status,
                "steps": procedure.steps,
                "requires_human_approval": procedure.requires_human_approval,
            }
            for procedure in procedures
        ]

        user_prompt = (
            f"SYNTHETIC SCENARIO:\n"
            f"{scenario.model_dump_json(indent=2)}\n\n"
            f"DETERMINISTIC RISK ASSESSMENT:\n"
            f"{assessment.model_dump_json(indent=2)}\n\n"
            f"RETRIEVED DRAFT PROCEDURES:\n"
            f"{json.dumps(procedure_details, indent=2)}\n\n"
            "Prepare a response draft containing:\n\n"
            "1. Acknowledgement of the situation.\n"
            "2. Relevant information from the supplied draft procedures (or explicit "
            "statement if none were retrieved).\n"
            "3. Human review and approval requirements.\n"
            "4. Missing information and limitations.\n\n"
            "Do not introduce instructions that are absent from the supplied procedures.\n"
            "Do not present this draft as an approved institutional protocol."
        )

        return system_prompt, user_prompt

    def generate_with_trace(
        self,
        scenario: Scenario,
        assessment: RiskAssessment,
        procedures: list[SOPProcedure],
    ) -> tuple[str, str, str]:
        system_prompt, user_prompt = self.build_prompts(
            scenario=scenario,
            assessment=assessment,
            procedures=procedures,
        )

        response = self.provider.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

        if not response or not response.strip():
            raise ValueError("Response provider returned an empty draft.")

        return response.strip(), system_prompt, user_prompt

    def generate(
        self,
        scenario: Scenario,
        assessment: RiskAssessment,
        procedures: list[SOPProcedure],
    ) -> str:
        draft, _, _ = self.generate_with_trace(
            scenario=scenario,
            assessment=assessment,
            procedures=procedures,
        )
        return draft
