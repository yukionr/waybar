#!/usr/bin/env python3
"""Check configurable RGBA endpoints in a temporary Hyprland preview."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import uuid
from PIL import Image


def layer_named(value, name):
    if isinstance(value, dict):
        if value.get('namespace') == name:
            return value
        children = value.values()
    elif isinstance(value, list):
        children = value
    else:
        return None
    for child in children:
        found = layer_named(child, name)
        if found:
            return found
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--shader', type=Path, default=Path(__file__).resolve().parents[1] / 'waybar_alpha.frag')
    parser.add_argument('--vertex', type=Path, default=Path.home() / '.config/cava/shaders/pass_through.vert')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='waybar-gradient-test-') as directory:
        root = Path(directory)
        shaders = root / 'config/cava/shaders'
        shaders.mkdir(parents=True)
        shutil.copyfile(args.vertex, shaders / 'pass_through.vert')
        shader = args.shader.read_text()
        needle = 'clamp(bars[bar], 0.0, 1.0)'
        assert needle in shader, 'Unable to inject deterministic bar height'
        (shaders / 'fixture.frag').write_text(shader.replace(needle, '0.75', 1))
        (root / 'cava.conf').write_text('[output]\nmethod = sdl_glsl\nsdl_width = 336\nsdl_height = 60\nvertex_shader = pass_through.vert\nfragment_shader = fixture.frag\ncontinuous_rendering = 1\n')
        (root / 'style.css').write_text('window#waybar { background: white; }\n')
        name = 'gradient-test-' + uuid.uuid4().hex
        cava = {'cava_config': str(root / 'cava.conf'), 'bars': 28, 'framerate': 30, 'sleep_timer': 0, 'method': 'pulse', 'bar_delimiter': 0, 'format-icons': ['', ''], 'bar-bottom-color': 'rgba(255, 0, 0, 1.0)', 'bar-top-color': 'rgba(0, 0, 255, 0.25)'}
        config = {'name': name, 'layer': 'overlay', 'position': 'top', 'height': 60, 'width': 336, 'margin-top': 100, 'exclusive': False, 'modules-center': ['cava'], 'cava': cava}
        (root / 'config.json').write_text(json.dumps(config))
        env = dict(os.environ, XDG_CONFIG_HOME=str(root / 'config'), GDK_BACKEND='wayland')
        with (root / 'preview.log').open('w+') as log:
            process = subprocess.Popen([str(args.binary.resolve()), '-c', str(root / 'config.json'), '-s', str(root / 'style.css')], env=env, stdout=log, stderr=log)
            try:
                time.sleep(4)
                assert process.poll() is None, 'Preview exited early'
                layer = layer_named(json.loads(subprocess.check_output(['hyprctl', 'layers', '-j'])), name)
                assert layer, 'Preview layer missing'
                geometry = f"{layer['x']},{layer['y']} {layer['w']}x{layer['h']}"
                subprocess.run(['grim', '-g', geometry, str(root / 'frame.png')], check=True)
                with Image.open(root / 'frame.png') as frame:
                    assert frame.size == (336, 60), frame.size
                    lower = frame.convert('RGB').getpixel((4, 54))
                    upper = frame.convert('RGB').getpixel((4, 18))
                    empty = frame.convert('RGB').getpixel((4, 3))
                    gap = frame.convert('RGB').getpixel((11, 54))
                assert min(empty) >= 245 and min(gap) >= 245, (empty, gap)
                assert lower[0] > lower[2] + 100, ('bottom color ignored', lower)
                assert upper[2] > upper[0] + 20 and upper[1] > lower[1] + 50, ('top RGBA ignored', upper, lower)
                log.flush()
                log.seek(0)
                assert 'Shader compilation error' not in log.read()
                print('PASS: configured colors and opacity render over a transparent background')
            finally:
                process.terminate()
                process.wait(timeout=5)


if __name__ == '__main__':
    main()
