import json
from pathlib import Path

from schemas.response import PipelineResponse

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class OutputWriter:
    """Persist structured pipeline responses as formatted JSON files."""

    def __init__(self, output_directory: str | Path | None = None):
        self.output_directory = (
            Path(output_directory)
            if output_directory is not None
            else _PROJECT_ROOT / "outputs"
        )
        try:
            self.output_directory.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise RuntimeError(
                f"Failed to initialize output directory '{self.output_directory}': {error}"
            ) from error

    def save(self, result: PipelineResponse) -> str:
        file_path = self.output_directory / f"{result.run_id}.json"

        try:
            with file_path.open("w", encoding="utf-8") as file:
                json.dump(
                    result.model_dump(mode="json"),
                    file,
                    indent=4,
                    ensure_ascii=False,
                )
        except OSError as error:
            raise RuntimeError(
                f"Failed to write output file '{file_path}': {error}"
            ) from error

        return str(file_path)
