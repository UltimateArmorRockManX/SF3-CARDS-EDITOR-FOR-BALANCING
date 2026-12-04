"""Resolve native build tools, including dotted executable names on Windows."""
import os
from pathlib import Path
import shutil


def llvm_tool(name):
    names = (name, 'llvm-readelf') if name == 'readelf' else (name,)
    for candidate in names:
        found = shutil.which(candidate)
        if found:
            return str(Path(found).resolve())
    tool_root = Path(__file__).resolve().parents[2] / '.tools'
    suffix = '.exe' if os.name == 'nt' else ''
    for folder in sorted(tool_root.glob('llvm-mingw-*'), reverse=True):
        for candidate in names:
            executable = folder / 'bin' / (candidate + suffix)
            if executable.is_file():
                return str(executable)
    raise RuntimeError(f'Missing native build tool: {name}; install LLVM and add its bin directory to PATH')
