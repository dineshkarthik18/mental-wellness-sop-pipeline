from schemas.assessment import RiskAssessment
from schemas.sop import SOPProcedure, SOPSource


class SOPRetrievalAgent:
    """Retrieve applicable SOP draft procedures and validate source integrity."""

    def retrieve(
        self,
        assessment: RiskAssessment,
        procedures: list[SOPProcedure],
        sources: list[SOPSource],
    ) -> tuple[list[SOPProcedure], list[SOPSource]]:
        source_lookup: dict[str, SOPSource] = {}
        for source in sources:
            if source.source_id in source_lookup:
                raise ValueError(
                    f"Duplicate source ID detected: {source.source_id}"
                )
            source_lookup[source.source_id] = source

        seen_procedure_ids: set[str] = set()
        for procedure in procedures:
            if procedure.procedure_id in seen_procedure_ids:
                raise ValueError(
                    f"Duplicate procedure ID detected: {procedure.procedure_id}"
                )
            seen_procedure_ids.add(procedure.procedure_id)

            missing_for_proc = set(procedure.source_ids) - set(source_lookup)
            if missing_for_proc:
                raise ValueError(
                    f"Procedure {procedure.procedure_id} references unknown "
                    f"sources: {sorted(missing_for_proc)}"
                )

            unverified_for_proc = sorted(
                sid
                for sid in procedure.source_ids
                if source_lookup[sid].verification_status == "unverified"
            )
            if unverified_for_proc:
                raise ValueError(
                    f"Procedure {procedure.procedure_id} references unverified "
                    f"sources: {unverified_for_proc}"
                )

            if (
                set(procedure.source_ids) == {"WHO-PFA-2011"}
                and any(
                    level in {"high", "undetermined"}
                    for level in procedure.applicable_risk_levels
                )
            ):
                raise ValueError(
                    f"Procedure {procedure.procedure_id} cites only WHO-PFA-2011 "
                    "and cannot be applied to high or undetermined risk levels."
                )

        # Match only procedures explicitly applicable to the routed category.
        matching_procedures = [
            procedure
            for procedure in procedures
            if assessment.risk_level in procedure.applicable_risk_levels
        ]

        # Do not return low/moderate-only procedures for high or undetermined risk.
        if assessment.risk_level in {"high", "undetermined"}:
            matching_procedures = [
                procedure
                for procedure in matching_procedures
                if not set(procedure.applicable_risk_levels).issubset(
                    {"low", "moderate"}
                )
            ]

        required_source_ids = {
            source_id
            for procedure in matching_procedures
            for source_id in procedure.source_ids
        }

        retrieved_sources = [
            source_lookup[source_id]
            for source_id in sorted(required_source_ids)
        ]

        return matching_procedures, retrieved_sources
