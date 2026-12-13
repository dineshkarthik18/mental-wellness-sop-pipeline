import json
from pathlib import Path

from schemas.sop import SOPProcedure, SOPSource


class ProcedureLoader:
    """Load and validate SOP draft procedure files against known sources."""

    def __init__(self, procedure_directory: str | Path | None = None):
        project_root = Path(__file__).resolve().parent.parent
        self.procedure_directory = (
            Path(procedure_directory)
            if procedure_directory is not None
            else project_root / "knowledge_base" / "procedures"
        )

    def load_procedures(
        self,
        sources: list[SOPSource],
    ) -> list[SOPProcedure]:
        if not self.procedure_directory.is_dir():
            raise FileNotFoundError(
                f"SOP procedure directory not found: {self.procedure_directory}"
            )

        source_lookup = {source.source_id: source for source in sources}
        source_ids = set(source_lookup)

        procedure_files = sorted(self.procedure_directory.glob("*.json"))
        if not procedure_files:
            raise ValueError(
                f"No SOP procedure files found in: {self.procedure_directory}"
            )

        procedures: list[SOPProcedure] = []
        procedure_ids: set[str] = set()

        for file_path in procedure_files:
            with file_path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            procedure = SOPProcedure.model_validate(data)

            if procedure.procedure_id in procedure_ids:
                raise ValueError(
                    f"Duplicate procedure ID: {procedure.procedure_id}"
                )
            procedure_ids.add(procedure.procedure_id)

            missing_sources = set(procedure.source_ids) - source_ids
            if missing_sources:
                raise ValueError(
                    f"Unknown source IDs in {procedure.procedure_id}: "
                    f"{sorted(missing_sources)}"
                )

            unverified_sources = sorted(
                sid
                for sid in procedure.source_ids
                if source_lookup[sid].verification_status == "unverified"
            )
            if unverified_sources:
                raise ValueError(
                    f"Procedure {procedure.procedure_id} references unverified "
                    f"sources: {unverified_sources}"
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
                    "and must not be mapped to high or undetermined risk levels."
                )

            procedures.append(procedure)

        return procedures
