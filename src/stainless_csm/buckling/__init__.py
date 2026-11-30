"""Finite strip buckling of the section templates (EN 1993-1-4:2025, B.5.2(2)).

The finite strip solves are small dense eigenproblems; BLAS threads only slow them down. These
defaults take effect when this package is imported before NumPy is first loaded, and a value the
caller has already set wins.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
