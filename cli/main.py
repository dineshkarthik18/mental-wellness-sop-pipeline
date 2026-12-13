import json
from pathlib import Path
from uuid import uuid4

import typer
from dotenv import load_dotenv
from rich.console import Console

from knowledge_base.procedure_loader import ProcedureLoader
from knowledge_base.source_loader import SourceLoader
from pipeline.orchestrator import CrisisResponsePipeline
from pipeline.output_writer import OutputWriter
from pipeline.run_logger import RunLogger
from pipeline.transcript_logger import TranscriptLogger
from providers.factory import create_provider
from providers.openai_provider import sanitize_error_message

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

app = typer.Typer(
    help="Mental Wellness Crisis Response SOP Pipeline (non-clinical demonstration)."
)
console = Console()


def _resolve_scenario_path(scenario_file: Path) -> Path:
    if scenario_file.is_file():
        return scenario_file
    if not scenario_file.is_absolute():
        candidate = _PROJECT_ROOT / scenario_file
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"Scenario file not found: {scenario_file}")


@app.command()
def run(
    scenario_file: Path = typer.Argument(  # noqa: B008
        ...,
        help="Path to a synthetic scenario JSON file.",
    ),
    provider: str = typer.Option(
        "mock",
        "--provider",
        help="Response drafting provider: mock or openai.",
    ),
    model: str | None = typer.Option(
        None,
        "--model",
        help="Model name override when using the openai provider.",
    ),
    output_dir: Path | None = typer.Option(  # noqa: B008
        None,
        "--output-dir",
        help="Directory to write pipeline JSON outputs (default: project outputs/).",
    ),
    log_dir: Path | None = typer.Option(  # noqa: B008
        None,
        "--log-dir",
        help="Directory to write JSONL audit logs (default: project logs/).",
    ),
    transcript_dir: Path | None = typer.Option(  # noqa: B008
        None,
        "--transcript-dir",
        help="Directory to write provider transcripts (default: project transcripts/).",
    ),
):
    env_file = _PROJECT_ROOT / ".env"
    if env_file.is_file():
        load_dotenv(dotenv_path=env_file, override=False)
    else:
        load_dotenv(override=False)

    run_logger = RunLogger(log_directory=log_dir)
    transcript_logger = TranscriptLogger(transcript_directory=transcript_dir)
    output_writer = OutputWriter(output_directory=output_dir)

    selected_provider_name = provider.lower().strip()
    selected_model: str | None = model
    pipeline: CrisisResponsePipeline | None = None

    try:
        resolved_path = _resolve_scenario_path(scenario_file)

        try:
            with resolved_path.open("r", encoding="utf-8") as file:
                scenario_data = json.load(file)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Invalid JSON in scenario file '{resolved_path}': "
                f"{error.msg} (line {error.lineno}, column {error.colno})."
            ) from error

        if not isinstance(scenario_data, dict):
            raise TypeError(
                f"Scenario file '{resolved_path}' must contain a JSON object."
            )

        sources = SourceLoader().load_sources()
        procedures = ProcedureLoader().load_procedures(sources)

        selected_provider = create_provider(provider, model=model)
        selected_provider_name = selected_provider.provider_name
        selected_model = selected_provider.model_name

        pipeline = CrisisResponsePipeline(
            provider=selected_provider,
            procedures=procedures,
            sources=sources,
        )

        result = pipeline.run(scenario_data)

        output_path = output_writer.save(result)
        log_path = run_logger.log_run(result, output_location=output_path)

        transcript_path: str | None = None
        if pipeline.last_interaction is not None:
            transcript_path = transcript_logger.log_transcript(
                **pipeline.last_interaction
            )

        console.print("\n[bold green]Pipeline execution completed.[/bold green]")
        console.print_json(result.model_dump_json(indent=2))
        console.print(f"\n[bold cyan]Output saved:[/bold cyan] {output_path}")
        console.print(f"[bold cyan]Run log saved:[/bold cyan] {log_path}")
        if transcript_path:
            console.print(
                f"[bold cyan]Transcript saved:[/bold cyan] {transcript_path}"
            )

    except Exception as error:  # noqa: BLE001
        if pipeline is not None and pipeline.last_interaction is not None:
            try:
                transcript_logger.log_transcript(**pipeline.last_interaction)
            except (OSError, RuntimeError, TypeError, ValueError) as log_error:
                console.print(
                    "[yellow]Warning: provider transcript could not be saved "
                    f"({type(log_error).__name__}).[/yellow]"
                )
            failure_run_id = pipeline.last_interaction["run_id"]
        else:
            failure_run_id = str(uuid4())

        try:
            run_logger.log_failure(
                run_id=failure_run_id,
                scenario_id=None,
                provider=selected_provider_name,
                model=selected_model,
                error=error,
            )
        except (OSError, RuntimeError, TypeError, ValueError) as log_error:
            console.print(
                "[yellow]Warning: failure audit record could not be saved "
                f"({type(log_error).__name__}).[/yellow]"
            )

        safe_message = sanitize_error_message(str(error))
        console.print(
            f"\n[bold red]Pipeline execution failed:[/bold red] "
            f"{type(error).__name__}: {safe_message}"
        )
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
