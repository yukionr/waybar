#!/usr/bin/env python3
"""Build the real Custom parser fixture against an existing Meson build."""
import json
import os
import resource
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
build = Path(sys.argv[1]).resolve()
root = Path(__file__).resolve().parents[1]
database = json.loads((build / 'compile_commands.json').read_text())
entry = next(row for row in database if row['file'].endswith('/src/modules/custom.cpp'))
compile_command = shlex.split(entry['command']) + ['-UNDEBUG']
environment = dict(os.environ, CCACHE_DISABLE='1')
with tempfile.TemporaryDirectory(prefix='waybar-menu-test-') as temporary:
    obj = str(Path(temporary) / 'menu-labels.o')
    binary = str(Path(temporary) / 'menu-labels')
    compile_command[compile_command.index('-o') + 1] = obj
    compile_command[compile_command.index('-c') + 1] = str(root / 'tests/menu-labels.cpp')
    subprocess.run(compile_command, cwd=entry['directory'], env=environment, check=True)
    link = shlex.split(subprocess.check_output(['ninja', '-t', 'commands', 'waybar'], cwd=build, text=True).splitlines()[-1])
    link[link.index('-o') + 1] = binary
    main = next(arg for arg in link if arg.endswith('src_main.cpp.o'))
    link[link.index(main)] = obj
    subprocess.run(link, cwd=build, env=environment, check=True)
    menu = Path(temporary) / 'menu.xml'
    items = ''.join(f'<child><object class="GtkMenuItem" id="{name}"><property name="label">{name}</property></object></child>' for name in ['favorite', 'shuffle', 'repeat'])
    menu.write_text(f'<interface><object class="GtkMenu" id="menu">{items}</object></interface>')
    subprocess.run([binary, str(menu)], env=environment, check=True)
