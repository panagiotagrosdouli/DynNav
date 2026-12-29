"""Pinned input validation and run metadata for CPU pilots."""
import hashlib
import json
import platform
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import sklearn

START = time.perf_counter()


def source(url, digest):
    path = Path(sys.argv[1])
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected SHA-256 for {path}")
    return zipfile.ZipFile(path), dict(url=url, sha256=digest, bytes=path.stat().st_size)


def save(name, meta, runs):
    report = dict(source=meta, runs=runs, python=platform.python_version(),
                  numpy=np.__version__, sklearn=sklearn.__version__,
                  cpu=platform.machine(), elapsed_s=time.perf_counter()-START)
    Path(name+'.json').write_text(json.dumps(report, allow_nan=False, indent=1)+'\n')
