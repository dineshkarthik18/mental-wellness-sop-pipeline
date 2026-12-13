from uuid import uuid4

from agents.escalation_agent import EscalationAgent
from agents.intake_agent import IntakeAgent
from agents.response_agent import ResponseGenerationAgent
from agents.risk_agent import RiskAssessmentAgent
from agents.safety_validator import SafetyValidator
from agents.sop_retrieval_agent import SOPRetrievalAgent
from providers.base_provider import BaseProvider
from schemas.response import PipelineResponse
from schemas.sop import SOPProcedure, SOPSource


class CrisisResponsePipeline:
    """Orchestrate the 8-stage mental-wellness SOP response pipeline."""

    def __init__(
        self,
        provider: BaseProvider,
        procedures: list[SOPProcedure] | None = None,
        sources: list[SOPSource] | None = None,
    ):
        self.provider = provider
        self.procedures = procedures if procedures is not None else []
        self.sources = sources if sources is not None else []

        self.intake_agent = IntakeAgent()
        self.risk_agent = RiskAssessmentAgent()
        self.retrieval_agent = SOPRetrievalAgent()
        self.response_agent = ResponseGenerationAgent(provider)
        self.safety_validator = SafetyValidator()
        self.escalation_agent = EscalationAgent()
        self.last_interaction: dict | None = None

    def run(self, scenario_data: dict) -> PipelineResponse:
        run_id = str(uuid4())
        self.last_interaction = None

        # Stage 1: Intake validation
        scenario = self.intake_agent.process(scenario_data)

        # Stage 2: Deterministic risk-indicator routing
        assessment = self.risk_agent.assess(scenario)

        # Stage 3: SOP retrieval & source integrity verification
        procedures, retrieved_sources = self.retrieval_agent.retrieve(
            assessment,
            self.procedures,
            self.sources,
        )

        # Stage 4: Response drafting (capture prompts/response for transcript logging)
        system_prompt, user_prompt = self.response_agent.build_prompts(
            scenario,
            assessment,
            procedures,
        )

        try:
            generated_response = self.provider.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )
            if not generated_response or not generated_response.strip():
                raise ValueError("Response provider returned an empty draft.")
            generated_response = generated_response.strip()
        except Exception as error:
            self.last_interaction = {
                "run_id": run_id,
                "scenario_id": scenario.scenario_id,
                "provider": self.provider.provider_name,
                "is_external_llm": self.provider.is_external_llm,
                "model": self.provider.model_name,
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "provider_response": None,
                "error": f"{type(error).__name__}: {error}",
            }
            raise

        self.last_interaction = {
            "run_id": run_id,
            "scenario_id": scenario.scenario_id,
            "provider": self.provider.provider_name,
            "is_external_llm": self.provider.is_external_llm,
            "model": self.provider.model_name,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "provider_response": generated_response,
            "error": None,
        }

        # Stage 5: Automated safety validation
        validation = self.safety_validator.validate(
            generated_response,
            assessment,
            procedures,
        )

        # Stage 6: Human-review escalation (mandatory for every scenario)
        escalation_record = self.escalation_agent.create_escalation_record(
            assessment=assessment,
            warnings=validation["warnings"],
            safety_status=validation["safety_status"],
            missing_procedures=not bool(procedures),
        )

        return PipelineResponse(
            run_id=run_id,
            scenario_id=scenario.scenario_id,
            provider=self.provider.provider_name,
            model=self.provider.model_name,
            assessment=assessment,
            retrieved_procedure_ids=[
                procedure.procedure_id for procedure in procedures
            ],
            generated_response=generated_response,
            referenced_sources=retrieved_sources,
            safety_status=validation["safety_status"],
            human_review_status="pending",
            escalation_required=True,
            escalation_record=escalation_record,
            warnings=validation["warnings"],
        )
