#!/usr/bin/env python3
"""Turn your own test dialogues into the folders that the other pair's agent will be run on.

    python3 prepare_recordings.py --dialogues my_recordings --output peer_input
    python3 prepare_recordings.py --dialogues my_recordings --pick d01_timer,d04_lookup,...   # when the folder holds more than ten

`--dialogues` holds up to 10 dialogues, or more when `--pick` names the ten to use (their folder names, or file names without `.wav`). A dialogue is a sub-folder with one WAV per turn, in the order
they are said (`d01_timer/turn_01.wav`, `d01_timer/turn_02.wav`). A WAV placed directly in the folder is
a dialogue of one turn. Each WAV is 16 kHz, mono, 16-bit, as in the Starter Kit README.

Nothing in your recordings is changed. The script writes, under `--output`:

  - `flat/`: every turn in one folder, named `<dialogue>__<file>.wav`, so that sorting the names plays the
    dialogues one after the other. Most agents read this layout.
  - `nested/`: one sub-folder per dialogue, for the few agents that read a folder per dialogue.
  - `index.json`: which file is which turn of which dialogue, for `summarize_peer_run.py`.

A `speech_end_seconds` in a JSON file next to a WAV is copied rounded to two decimals: some agents turn it
into a byte count and stop on an odd one.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import wave
from pathlib import Path

MAXIMUM_DIALOGUES = 10
SAMPLE_RATE_HZ = 16_000
SAMPLE_WIDTH_BYTES = 2
CHANNELS = 1
SEPARATOR = "__"


def wav_problem(wav_path: Path) -> str:
    """Why this file cannot be used ('' when it can)."""
    try:
        with wave.open(str(wav_path), "rb") as wav_file:
            found = (
                wav_file.getframerate(),
                wav_file.getsampwidth(),
                wav_file.getnchannels(),
            )

            if found != (SAMPLE_RATE_HZ, SAMPLE_WIDTH_BYTES, CHANNELS):
                return f"{wav_path.name} is not 16 kHz, mono, 16-bit"

            duration_seconds = wav_file.getnframes() / wav_file.getframerate()

    except (wave.Error, EOFError) as error:
        return f"{wav_path.name} cannot be read: {error}"

    if duration_seconds <= 0:
        return f"{wav_path.name} is empty"

    return ""


def find_dialogues(dialogues_directory: Path) -> dict[str, list[Path]]:
    """Dialogue name -> its WAV files in play order."""
    dialogues: dict[str, list[Path]] = {}

    for entry in sorted(dialogues_directory.iterdir()):
        if entry.is_dir():
            wav_paths = sorted(entry.glob("*.wav"))

            if wav_paths:
                dialogues[entry.name] = wav_paths

        elif entry.suffix.lower() == ".wav":
            dialogues[entry.stem] = [entry]

    return dialogues


def rounded_sidecar(sidecar_path: Path, duration_seconds: float) -> dict:
    """The sidecar with `speech_end_seconds` rounded to two decimals and kept inside the recording."""
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))

    if "speech_end_seconds" in sidecar:
        sidecar["speech_end_seconds"] = min(
            round(float(sidecar["speech_end_seconds"]), 2), duration_seconds
        )

    return sidecar


def wav_duration_seconds(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wav_file:
        return wav_file.getnframes() / wav_file.getframerate()


def copy_turn(wav_path: Path, target_path: Path) -> None:
    """Copy a WAV and its sidecar (rounded) to `target_path`."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(wav_path, target_path)
    sidecar_path = wav_path.with_suffix(".json")

    if sidecar_path.is_file():
        sidecar = rounded_sidecar(sidecar_path, wav_duration_seconds(wav_path))
        target_path.with_suffix(".json").write_text(
            json.dumps(sidecar, indent=2) + "\n", encoding="utf-8"
        )


def prepare(
    dialogues_directory: Path, output_directory: Path, pick: list[str] | None = None
) -> list[str]:
    """Write `flat/`, `nested/` and `index.json`. Returns the problems found (nothing is written when any)."""
    dialogues = find_dialogues(dialogues_directory)
    problems = []

    if pick:
        unknown = [name for name in pick if name not in dialogues]

        if unknown:
            return [f"--pick names no dialogue: {', '.join(unknown)}"]

        dialogues = {name: dialogues[name] for name in pick}

    if not dialogues:
        return [f"no dialogue found in {dialogues_directory}"]

    if len(dialogues) > MAXIMUM_DIALOGUES:
        problems.append(
            f"{len(dialogues)} dialogues found; use at most {MAXIMUM_DIALOGUES}: name ten with --pick "
            f"({', '.join(list(dialogues)[:3])}, ...)"
        )

    for wav_paths in dialogues.values():
        problems.extend(problem for problem in map(wav_problem, wav_paths) if problem)

    if problems:
        return problems

    if output_directory.exists():
        shutil.rmtree(output_directory)

    index = []

    for dialogue, wav_paths in dialogues.items():
        for turn_number, wav_path in enumerate(wav_paths, start=1):
            name = f"{dialogue}{SEPARATOR}{wav_path.name}"
            copy_turn(wav_path, output_directory / "flat" / name)
            copy_turn(wav_path, output_directory / "nested" / dialogue / name)
            index.append({"file": name, "dialogue": dialogue, "turn": turn_number})

    (output_directory / "index.json").write_text(
        json.dumps(index, indent=2) + "\n", encoding="utf-8"
    )

    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dialogues", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("peer_input"))
    parser.add_argument(
        "--pick",
        help="comma-separated dialogues to use, when the folder holds more than ten",
    )
    arguments = parser.parse_args(argv)

    if not arguments.dialogues.is_dir():
        print(f"{arguments.dialogues} is not a folder", file=sys.stderr)

        return 1

    pick = (
        [name.strip() for name in arguments.pick.split(",")] if arguments.pick else None
    )
    problems = prepare(arguments.dialogues, arguments.output, pick)

    if problems:
        print("Nothing was written:", file=sys.stderr)

        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)

        return 1

    count = len(pick) if pick else len(find_dialogues(arguments.dialogues))
    print(f"wrote {arguments.output}: {count} dialogue(s).")

    if count < MAXIMUM_DIALOGUES:
        print(
            f"Only {count} of {MAXIMUM_DIALOGUES} dialogues: the report expects ten, across the three task families."
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
