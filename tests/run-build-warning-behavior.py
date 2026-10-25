#!/usr/bin/env python3
"""Exercise journal parsing and Wayfire short/error writes in the actual sources."""

import json
import os
import resource
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
build = Path(sys.argv[1]).resolve()
root = Path(__file__).resolve().parents[1]
database = json.loads((build / "compile_commands.json").read_text())
entry = next(row for row in database if row["file"].endswith("/src/main.cpp"))
environment = dict(os.environ, CCACHE_DISABLE="1")
with tempfile.TemporaryDirectory(prefix="waybar-warning-behavior-") as temporary:
    obj = str(Path(temporary) / "behavior.o")
    binary = str(Path(temporary) / "behavior")
    source = Path(temporary) / "tested-main.cpp"
    source.write_text(
        (build.parent / "src/main.cpp")
        .read_text()
        .replace("\nint main(", "\nint waybar_program_main(", 1)
    )
    command = shlex.split(entry["command"]) + [
        "-UNDEBUG",
        '-DWAYBAR_SOURCE_MAIN="' + str(source) + '"',
    ]
    command[command.index("-o") + 1] = obj
    command[command.index("-c") + 1] = str(root / "tests/build-warning-behavior.cpp")
    for flag in ["-MF", "-MQ"]:
        if flag in command:
            command[command.index(flag) + 1] = obj + (".d" if flag == "-MF" else "")
    subprocess.run(command, cwd=entry["directory"], env=environment, check=True)
    link = shlex.split(
        subprocess.check_output(
            ["ninja", "-t", "commands", "waybar"], cwd=build, text=True
        ).splitlines()[-1]
    )
    link[link.index("-o") + 1] = binary
    main = next(arg for arg in link if arg.endswith("src_main.cpp.o"))
    link[link.index(main)] = obj
    link += ["-Wl,--wrap=write"]
    subprocess.run(link, cwd=build, env=environment, check=True)
    failed = False
    for case in ["journal", "wayfire"]:
        result = subprocess.run([binary, case], env=environment, check=False)
        print(case, "PASS" if result.returncode == 0 else "FAIL", flush=True)
        failed |= result.returncode != 0
    sys.exit(int(failed))
