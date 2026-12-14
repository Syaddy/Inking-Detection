# Custom PyInstaller hook for torch to avoid mixed-version CUDA DLL packaging.
# PyInstaller's default torch hook can bundle stale CUDA libraries from other
# installations on the machine (for example cublas64_11.dll), which then causes
# WinError 193 when the frozen app starts.
import glob
import os

import torch
from PyInstaller.utils.hooks import collect_submodules

hiddenimports = collect_submodules('torch') + [
    'torch',
    'torch._C',
    'torch.utils',
    'torch.cuda',
    'torch.nn',
    'torch.nn.functional',
]

binaries = []
lib_dir = os.path.join(os.path.dirname(torch.__file__), 'lib')
if os.path.isdir(lib_dir):
    patterns = [
        '*.dll',
        '*.so',
        '*.so.*',
    ]
    for pattern in patterns:
        for dll_path in glob.glob(os.path.join(lib_dir, pattern)):
            # Only bundle the active torch installation's runtime payload. This avoids
            # pulling in foreign CUDA libraries from other installs that are on PATH.
            binaries.append((dll_path, '.'))

# Keep data files minimal and do not include unrelated package directories.
datas = []
