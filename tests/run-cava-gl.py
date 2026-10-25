#!/usr/bin/env python3
"""Check the actual CAVA GL widget on a disposable Wayland display."""
import argparse
import json
import os
from pathlib import Path
import resource
import shlex
import subprocess
import tempfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('build',type=Path)
parser.add_argument('--capture',type=Path,required=True)
parser.add_argument('--scale',choices=['1','2'],default='1',help='Expected compositor output scale')
args=parser.parse_args()
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
build=args.build.resolve()
root=Path(__file__).resolve().parents[1]
database=json.loads((build/'compile_commands.json').read_text())
entry=next(row for row in database if row['file'].endswith('/src/modules/cava/cavaGLSL.cpp'))
environment=dict(os.environ,CCACHE_DISABLE='1',GDK_BACKEND='wayland')
with tempfile.TemporaryDirectory(prefix='wb-cava-gl-') as temporary:
    task=Path(temporary)
    shaders=task/'config/cava/shaders'
    shaders.mkdir(parents=True)
    environment['XDG_CONFIG_HOME']=str(task/'config')
    (shaders/'pass_through.vert').write_text('#version 330\nlayout(location=0) in vec3 vertexPosition_modelspace;\nout vec2 fragCoord;\nvoid main(){gl_Position=vec4(vertexPosition_modelspace,1);fragCoord=(vertexPosition_modelspace.xy+vec2(1))/2.0;}\n')
    shader=(root/'waybar_alpha.frag').read_text()
    assert 'clamp(bars[bar], 0.0, 1.0)' in shader
    (shaders/'fixture.frag').write_text(shader.replace('clamp(bars[bar], 0.0, 1.0)','0.75',1))
    config=task/'cava.conf'
    config.write_text('[input]\nmethod=fifo\nsource=/dev/zero\n[output]\nmethod=sdl_glsl\nsdl_width=336\nsdl_height=60\nvertex_shader=pass_through.vert\nfragment_shader=fixture.frag\ncontinuous_rendering=1\n')
    obj=str(task/'cava-gl.o')
    binary=str(task/'cava-gl')
    command=shlex.split(entry['command'])+['-UNDEBUG']
    command[command.index('-o')+1]=obj
    command[command.index('-c')+1]=str(root/'tests/cava-gl.cpp')
    subprocess.run(command,cwd=entry['directory'],env=environment,check=True)
    link=shlex.split(subprocess.check_output(['ninja','-t','commands','waybar'],cwd=build,text=True).splitlines()[-1])
    link[link.index('-o')+1]=binary
    main=next(arg for arg in link if arg.endswith('src_main.cpp.o'))
    link[link.index(main)]=obj
    subprocess.run(link,cwd=build,env=environment,check=True)
    subprocess.run([binary,str(config),str(args.capture.resolve()),args.scale],env=environment,check=True,timeout=15)
