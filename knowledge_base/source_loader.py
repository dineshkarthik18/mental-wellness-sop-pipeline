import json
from pathlib import Path

from schemas.sop import SOPSource


class SourceLoader:
    """Load and validate external SOP source metadata."""

    def __init__(self, source_file: str | Path | None = None):
        project_root = Path(__file__).resolve().parent.parent
        self.source_file = (
            Path(source_file)
            if source_file is not None
            else project_root / "knowledge_base" / "sources" / "sources.json"
        )

    def load_sources(self) -> list[SOPSource]:
        if not self.source_file.is_file():
            raise FileNotFoundError(
                f"Source file not found: {self.source_file}"
            )

        with self.source_file.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list) or not data:
            raise ValueError(
                "Source file must contain a non-empty JSON list."
            )

        sources: list[SOPSource] = []
        seen_ids: set[str] = set()

        for item in data:
            source = SOPSource.model_validate(item)
            if source.source_id in seen_ids:
                raise ValueError(
                    f"Duplicate source ID detected: {source.source_id}"
                )
            seen_ids.add(source.source_id)
            sources.append(source)

        return sources
