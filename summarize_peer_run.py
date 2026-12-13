#!/usr/bin/env python3
"""Turn the trace of a peer run into a page you can read and judge, one dialogue at a time.

    python3 summarize_peer_run.py --run peer_work/T07/run-20261212-101500

The run folder is the one `run_peer_test.sh` printed. The script reads its `run_output/peer/trace.jsonl` (or, for an
agent that writes one trace per dialogue, every `run_output/peer/<dialogue>/trace.jsonl`) and the
`index.json` made by `prepare_recordings.py`, and writes `dialogues.md` in the run folder: what the agent heard
(its own transcript of your voice), what it replied, and how long it took to start speaking. You judge each
dialogue yourself; the script never scores anything.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

NANOSECONDS_PER_MILLISECOND = 1_000_000
TRACE_PATH = Path("run_output") / "peer" / "trace.jsonl"
PEER_OUTPUT_PATH = Path("run_output") / "peer"
INDEX_PATH = Path("peer_input") / "index.json"


def find_trace_paths(run_folder: Path) -> list[Path]:
    """The one trace of the run, or the trace of each dialogue when the agent writes them apart."""
    single_path = run_folder / TRACE_PATH

    if single_path.is_file():
        return [single_path]

    return sorted((run_folder / PEER_OUTPUT_PATH).glob("*/trace.jsonl"))


def read_records(trace_path: Path) -> list[dict]:
    with trace_path.open(encoding="utf-8") as trace_file:
        return [json.loads(line) for line in trace_file if line.strip()]


def time_to_first_audio_milliseconds(record: dict) -> float | None:
    events = record.get("events", {})

    if "end_of_user_speech" not in events or "tts_first_audio" not in events:
        return None

    return (
        events["tts_first_audio"] - events["end_of_user_speech"]
    ) / NANOSECONDS_PER_MILLISECOND


def table_cell(text: str) -> str:
    """Text that fits inside a Markdown table cell."""
    return (text or "").replace("|", "/").replace("\n", " ").strip() or "(empty)"


def summarize(index: list[dict], records: list[dict]) -> str:
    """The Markdown page. A turn the agent never answered is listed as such."""
    record_by_file = {
        Path(record.get("extras", {}).get("recording", "")).name: record
        for record in records
    }
    lines = ["# What the other agent did on your dialogues", ""]
    dialogues: dict[str, list[dict]] = {}

    for entry in index:
        dialogues.setdefault(entry["dialogue"], []).append(entry)

    answered = 0

    for dialogue, entries in dialogues.items():
        lines += [
            f"## {dialogue}",
            "",
            "| turn | what it heard | what it replied | first audio |",
            "|---|---|---|---|",
        ]

        for entry in entries:
            record = record_by_file.get(entry["file"])

            if record is None:
                lines.append(f"| {entry['turn']} | (no answer in the trace) | | |")
                continue

            answered += 1
            extras = record.get("extras", {})
            milliseconds = time_to_first_audio_milliseconds(record)
            speed = "-" if milliseconds is None else f"{milliseconds:.0f} ms"
            lines.append(
                f"| {entry['turn']} | {table_cell(extras.get('transcript', ''))} "
                f"| {table_cell(extras.get('reply', ''))} | {speed} |"
            )

        lines += ["", "Your verdict: success / graceful failure / failure. Note:", ""]

    lines.insert(
        2,
        f"{answered} of {len(index)} turns were answered. Judge each dialogue as a whole; a wrong number heard by the ASR is the agent's failure too. The dialogues ran back to back in one session, so a timer or reminder from an earlier dialogue may still be there: do not count that against the agent.",
    )
    lines.insert(3, "")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", type=Path, required=True, help="the run folder")
    arguments = parser.parse_args(argv)
    trace_paths = find_trace_paths(arguments.run)
    index_path = arguments.run / INDEX_PATH

    if not trace_paths or not index_path.is_file():
        print(
            f"No trace under {arguments.run / PEER_OUTPUT_PATH} or no {index_path}: has the job finished, and did it write a trace? Look at its .out and .err files.",
            file=sys.stderr,
        )

        return 1

    records = [record for path in trace_paths for record in read_records(path)]
    page = summarize(json.loads(index_path.read_text(encoding="utf-8")), records)
    (arguments.run / "dialogues.md").write_text(page, encoding="utf-8")
    print(f"wrote {arguments.run / 'dialogues.md'}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
