"""Prueba de Luces 03.1 sin juego ni GPU. Python 3 y GCC o Clang con C++20.
Desde la raíz del código fuente, ejecuta python3 tests/check_luces.py Datos/Enhanced
"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
import sys

base = Path(sys.argv[1] if len(sys.argv) > 1 else 'Datos/Enhanced')
shader = (base/'scene.wgsl').read_bytes().replace(b'\r\n', b'\n')
if sha256(shader).hexdigest() != '833b0946922e12c53e592a38236bb56b295fde63412cd08d412fed5508cadf26':
    raise ValueError('El shader de escena difiere de Luces 03.1')

renderer = (base/'renderer.inc').read_text(encoding='utf-8')
def between(a, b):
    start = renderer.index(a)
    return renderer[start:renderer.index(b, start)]

# Ejecutar el mismo analizador del perfil y las mismas teclas que utiliza el motor.
fixture = r"""
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
enum SDL_Keycode { SDLK_F2, SDLK_F3, SDLK_F4 };
void logf(const char*,const char*,...) {}
""" + between('namespace enhanced {', 'struct Submission {') + between(
    'bool bypass = false;', 'bool snowReady(') + '}\n' + between(
    'void graphicsKey(', 'void graphicsBegin() {') + r"""
int main() {
    using namespace enhanced;
    const auto& o = options();
    assert(o.quality == 2 && !geometrySelected() && !geometryChanged);
    assert(!bypass && !o.split && !o.debug && o.normals && !o.taa);
    assert(o.diffuse == .90f && o.ambient == .84f && o.rim == .18f);
    assert(o.ao == .86f && o.shadow == .58f && !o.reflection && !o.wet);
    graphicsKey(SDLK_F2);
    assert(o.split && !geometryChanged && !bypass);
    graphicsKey(SDLK_F2);
    assert(!o.split && !geometryChanged);
    graphicsKey(SDLK_F3); assert(bypass);
    graphicsKey(SDLK_F3); assert(!bypass);
    graphicsKey(SDLK_F2);
    graphicsKey(SDLK_F3); assert(bypass && o.split);
    std::ofstream("MGS_Graficos.ini") <<
        "[Experimental]\nOclusion=0.25\nSombras=0.38\n[Mejorado]\nSombras=0.01\n";
    graphicsKey(SDLK_F4);
    assert(!bypass && !o.split && o.ao == .25f && o.shadow == .38f);
    assert(!geometryChanged && !geometrySelected());
}
"""
with TemporaryDirectory() as work:
    wd = Path(work)
    shutil.copyfile(base/'MGS_Graficos.ini', wd/'MGS_Graficos.ini')
    (wd/'main.cpp').write_text(fixture, encoding='utf-8')
    exe = wd/'check.exe'
    subprocess.run([os.environ.get('CXX', 'g++'), '-std=c++20', '-Wall', '-Wextra',
                    '-Werror', 'main.cpp', '-o', str(exe)], cwd=wd, check=True)
    env = dict(os.environ, MGS_GRAPHICS='2', MGS_GEOMETRY='0', MGS_MATERIALS='1')
    subprocess.run([str(exe)], env=env, cwd=wd, check=True)
print('OK  Luces 03.1, perfil Experimental, geometría original, F2, F3 y F4.')
