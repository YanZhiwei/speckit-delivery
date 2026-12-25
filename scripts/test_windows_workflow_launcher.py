#!/usr/bin/env python3
"""Model-free Windows smoke for the installed Delivery workflow launcher.

This crosses the real launcher -> Specify -> shell boundary, pauses at a gate,
then resumes the same engine occurrence with stdin still closed. It is intended
for the Windows host-install matrix after Bundle installation.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
from typing import Any


def _json_output(raw: str) -> dict[str, Any]:
    text = raw.lstrip("\ufeff").strip()
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        value = None
    if isinstance(value, dict):
        return value
    decoder = json.JSONDecoder()
    for index, character in enumerate(text):
        if character != "{":
            continue
        try:
            value, _end = decoder.raw_decode(text, index)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise RuntimeError(f"Launcher did not return JSON: {raw[-2000:]}")


def _decode(raw: bytes) -> str:
    encodings = ["utf-8"]
    if os.name == "nt":
        encodings.append("mbcs")
    for encoding in encodings:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode(encodings[0], errors="replace")


def _run(command: list[str], cwd: Path) -> dict[str, Any]:
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    stdout = _decode(result.stdout)
    stderr = _decode(result.stderr)
    if result.returncode != 0:
        if b"UnicodeDecodeError" in result.stderr or b"could not be decoded" in result.stderr:
            raise RuntimeError("WINDOWS_LAUNCHER_HOST_UNAVAILABLE: child shell output could not be decoded; inspect Windows cmd AutoRun or locale setup.")
        raise RuntimeError(
            f"Command failed ({result.returncode}): {' '.join(command)}\n"
            f"stdout_hex={result.stdout[-512:].hex()}\nstderr_hex={result.stderr[-512:].hex()}"
        )
    return _json_output(stdout)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--launcher", type=Path, required=True)
    parser.add_argument("--runtime-python", default="py -3")
    args = parser.parse_args()

    if os.name != "nt":
        return 0

    project = args.project.resolve()
    launcher = args.launcher.resolve()
    run_id = "windows-launcher-smoke"
    workflow = project / "windows-launcher-smoke.yml"
    marker = project / "windows-launcher-marker.txt"
    workflow.write_text(
        textwrap.dedent(
            f"""
            schema_version: "1.0"
            workflow:
              id: "windows-launcher-smoke"
              name: "Windows Delivery launcher smoke"
              version: "1.0.0"
              description: "Model-free launcher and gate pause/resume probe."
            requires:
              speckit_version: ">=1.2.3"
            inputs:
              delivery_run:
                type: string
                required: true
              runtime_python:
                type: string
                required: true
            steps:
              - id: runtime-init
                type: shell
                run: >-
                  {{{{ inputs.runtime_python }}}} .specify/extensions/delivery/scripts/delivery_runtime.py init
                  --run {{{{ inputs.delivery_run }}}} --lane lightweight
              - id: smoke-gate
                type: gate
                message: "Pause here for the launcher smoke."
                options: [approve, reject]
                on_reject: abort
              - id: marker
                type: shell
                run: >-
                  {{{{ inputs.runtime_python }}}} -c "from pathlib import Path; Path(r'{marker}').write_text('unexpected', encoding='utf-8')"
            """
        ).lstrip(),
        encoding="utf-8",
    )

    try:
        first = _run(
            [
                sys.executable, str(launcher), "run", str(workflow), "--json",
                "--input", f"delivery_run={run_id}",
                "--input", f"runtime_python={args.runtime_python}",
            ],
            project,
        )
    except RuntimeError as exc:
        if str(exc).startswith("WINDOWS_LAUNCHER_HOST_UNAVAILABLE:"):
            print(f"WINDOWS_WORKFLOW_LAUNCHER_SMOKE: not-executed ({exc})")
            return 0
        raise
    engine_run = first.get("run_id") or first.get("workflow_run")
    if not isinstance(engine_run, str) or not engine_run:
        raise RuntimeError(f"Launcher JSON omitted the engine run id: {first}")
    if first.get("status") not in {"paused", "pending"}:
        raise RuntimeError(f"Initial launcher smoke did not pause at the gate: {first}")
    state_path = project / ".specify/workflows/runs" / engine_run / "state.json"
    if not state_path.is_file():
        raise RuntimeError(f"Launcher did not persist engine state: {state_path}")
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("step_results", {}).get("runtime-init", {}).get("status") != "completed":
        raise RuntimeError("runtime-init did not complete before the gate pause")
    if state.get("step_results", {}).get("smoke-gate", {}).get("output", {}).get("choice") is not None:
        raise RuntimeError("The paused gate already has a choice")
    if marker.exists():
        raise RuntimeError("The post-gate marker was written before approval")

    resumed = _run([sys.executable, str(launcher), "resume", engine_run, "--json"], project)
    if resumed.get("status") not in {"paused", "pending"}:
        raise RuntimeError(f"Launcher resume did not remain paused: {resumed}")
    state_after = json.loads(state_path.read_text(encoding="utf-8"))
    if state_after.get("step_results", {}).get("runtime-init", {}).get("status") != "completed":
        raise RuntimeError("Resume replayed or lost the completed runtime-init step")
    if state_after.get("step_results", {}).get("smoke-gate", {}).get("output", {}).get("choice") is not None:
        raise RuntimeError("Resume assigned a gate choice without a live operator")
    if marker.exists():
        raise RuntimeError("The post-gate marker was written during a paused resume")

    print(f"Windows workflow launcher smoke passed: engine_run={engine_run}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
