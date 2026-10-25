#!/usr/bin/env python3
"""Compile the affected units with the reported diagnostics treated as errors."""

import concurrent.futures
import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

build = Path(sys.argv[1]).resolve()
database = json.loads((build / "compile_commands.json").read_text())
files = [
    "idle_inhibitor.cpp",
    "factory.cpp",
    "main.cpp",
    "battery.cpp",
    "wayfire/backend.cpp",
    "mpris/mpris.cpp",
    "wireplumber.cpp",
]
warnings = [
    "-Werror=reorder",
    "-Werror=maybe-uninitialized",
    "-Werror=unused-result",
    "-Werror=deprecated-enum-enum-conversion",
]
environment = dict(os.environ, CCACHE_DISABLE="1")
with tempfile.TemporaryDirectory(prefix="wb-warnings-") as temporary:

    def compile_file(filename):
        entry = next(
            row
            for row in database
            if row["file"].endswith("/src/" + filename)
            or row["file"].endswith("/src/modules/" + filename)
        )
        command = shlex.split(entry["command"]) + warnings
        obj = str(Path(temporary) / filename.replace("/", "-"))
        for flag, suffix in [("-o", ".o"), ("-MF", ".d"), ("-MQ", ".o")]:
            if flag in command:
                command[command.index(flag) + 1] = obj + suffix
        result = subprocess.run(
            command,
            check=False,
            cwd=entry["directory"],
            env=environment,
            capture_output=True,
            text=True,
        )
        return filename, result

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(compile_file, files))
    failed = False
    for filename, result in results:
        print(filename, "PASS" if result.returncode == 0 else "FAIL")
        if result.returncode:
            failed = True
            print(result.stderr)
    if failed:
        sys.exit(1)
    entry = next(row for row in database if row["file"].endswith("/src/factory.cpp"))
    sentinel = Path(temporary) / "own-enums.cpp"
    sentinel.write_text(
        '#include "modules/wireplumber.hpp"\nenum First{first=1}; enum Second{second=2}; int flags=first & second;\n'
    )
    command = shlex.split(entry["command"]) + warnings
    command[command.index("-c") + 1] = str(sentinel)
    for flag, suffix in [("-o", ".o"), ("-MF", ".d"), ("-MQ", ".o")]:
        if flag in command:
            command[command.index(flag) + 1] = str(
                Path(temporary) / ("sentinel" + suffix)
            )
    result = subprocess.run(
        command,
        cwd=entry["directory"],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode and "deprecated-enum-enum-conversion" in result.stderr, (
        "Project enum warnings must remain enabled"
    )
    print("Project enum diagnostics remain enabled after the WirePlumber include.")
