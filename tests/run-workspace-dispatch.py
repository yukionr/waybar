#!/usr/bin/env python3
"""Compile and test the real IPC backend against disposable Unix sockets."""
from pathlib import Path
import os
import resource
import shlex
import socket
import subprocess
import sys
import tempfile
import threading

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
source = Path(sys.argv[1]).resolve()
flags = shlex.split(subprocess.check_output(['pkg-config', '--cflags', '--libs', 'gtkmm-3.0', 'jsoncpp', 'spdlog'], text=True))
with tempfile.TemporaryDirectory(prefix='wb-ipc-') as temporary:
    runtime = Path(temporary)
    binary = runtime / 'workspace-dispatch'
    subprocess.run(['c++', '-std=c++20', '-UNDEBUG', '-pthread', '-I' + str(source/'include'),
                    str(Path(__file__).with_name('workspace-dispatch.cpp')), str(source/'src/modules/hyprland/backend.cpp'),
                    *flags, '-o', str(binary)], check=True)
    subprocess.run([binary], check=True)
    folder = runtime/'hypr/test'
    folder.mkdir(parents=True)
    environment = dict(os.environ, XDG_RUNTIME_DIR=str(runtime), HYPRLAND_INSTANCE_SIGNATURE='test')
    cases = [
        ('configProvider: lua\n', 'workspace', '3', '/dispatch hl.dsp.focus({ workspace = "3" })'),
        ('configProvider: lua\n', 'workspace', 'name:editor', '/dispatch hl.dsp.focus({ workspace = "name:editor" })'),
        ('configProvider: lua\n', 'focusworkspaceoncurrentmonitor', '2', '/dispatch hl.dsp.focus({ workspace = "2", on_current_monitor = true })'),
        ('configProvider: lua\n', 'togglespecialworkspace', 'scratch', '/dispatch hl.dsp.workspace.toggle_special("scratch")'),
        ('configProvider: lua\n', 'togglespecialworkspace', '', '/dispatch hl.dsp.workspace.toggle_special()'),
        ('configProvider: hyprlang\n', 'workspace', '3', 'dispatch workspace 3'),
        ('old compositor\n', 'workspace', 'name:editor', 'dispatch workspace name:editor'),
    ]
    for provider, dispatcher, argument, expected in cases:
        path=folder/'.socket.sock'
        server=socket.socket(socket.AF_UNIX)
        server.bind(str(path))
        server.listen()
        server.settimeout(5)
        received=[]
        errors=[]
        def serve():
            try:
                for reply in [provider, 'ok']:
                    connection,_=server.accept()
                    with connection:
                        received.append(connection.recv(8192).decode())
                        connection.sendall(reply.encode())
            except Exception as error:
                errors.append(error)
        thread=threading.Thread(target=serve)
        thread.start()
        try:
            result=subprocess.run([binary, dispatcher, argument], env=environment, capture_output=True, text=True, timeout=6, check=True)
            thread.join(6)
            assert not thread.is_alive() and not errors, errors
            assert received==['systeminfo',expected], received
            assert result.stdout.endswith('ok'), result.stdout
        finally:
            server.close()
            path.unlink()
    print(f'{len(cases)} real IPC socket cases passed without a desktop session.')
