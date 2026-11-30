# pyCUFSM spike (plan.md section 4g, step 1)

Date: 2026-11-30. Package: `pycufsm==0.2.0` (PyPI, AFL-3.0), run on CPython 3.12, NumPy 2.3.5,
SciPy 1.18.1. Code: `src/stainless_csm/buckling/solver.py`; tests: `tests/test_buckling_spike.py`.

## Verdict

**NO-GO for the plan as written, GO for the signature curve alone.**

- The finite strip solve (critical stress against half-wavelength, mode shapes) passes every
  numerical target of section 4g, within 0.2 % of the prototype values.
- The cFSM classification into G, D, L, O, which was the reason to prefer pyCUFSM to our own solver,
  does not work for the template sections:
  - I-section and T-section (a node where three strips meet): pyCUFSM raises an error (see below).
  - Angle: raises an error (`could not broadcast input array from shape (52,53) into shape (52,52)`).
  - Square tube (closed section): runs but returns meaningless shares (G = D = 0 where the mode is an
    internal plate in local buckling; L 0.21, O 0.79) after a NaN warning. cFSM is defined for open
    sections only.
  - Open, unbranched section (the lipped channel): runs, and gives plausible shares at the distortional
    minimum, but 36 % "other" at the local minimum (see table).
- So the I-section shares asked for in item 3 of the spike cannot be obtained from pyCUFSM, and the
  rule "take the first minimum when its dominant mode is local" cannot be applied by the engine to
  I-sections through pyCUFSM.

Per the instruction of 4g, the fallback was not built. What stays open for the decision:

1. Use pyCUFSM for the signature curve and the mode shape only (it is correct and fast enough), and
   decide the local minimum without the cFSM split, for example from the mode shape (the web and
   flange displacement pattern, see "I-section mode" below) or by the plan's fallback: a local-only
   curve with the fold lines held, plus an approximate G, D, L split from the junction translations,
   written in our own code.
2. Vendor a patched copy of `constr_yu_yd` (three bugs found, see below) and check the result against
   a cFSM reference. Not done: a patch of pyCUFSM internals would be unmaintainable and, after the
   three fixes tried, the I-section still gave zero distortional modes and a failing least squares solve, so
   more is wrong than those lines.
3. Drop the G, D, L, O bar from the plan (the Help topic can describe the mode from the shape).

## Installation findings

- `uv pip install pycufsm==0.2.0` works (wheel with a compiled Cython `analysis_c`; scipy added).
- **pyCUFSM 0.2.0 does not run on NumPy 2.4 or later.** `int(np.argwhere(...).reshape(1))` (a
  one-element array converted to a scalar, deprecated since NumPy 1.25) is an error from NumPy 2.4
  (`TypeError: only 0-dimensional arrays can be converted to Python scalars` in `k_kg_global`).
  The unpinned install picked NumPy 2.5.5 and failed. Tested: 2.3.5 works, 2.4.4 fails.
  `pyproject.toml` therefore has `numpy>=1.26,<2.4` next to `pycufsm==0.2.0`. NumPy 2.3 supports
  Python 3.11 to 3.13 (check 3.14 before Vercel or the new host moves to it).
- NumPy 2.3 prints thousands of deprecation warnings from pyCUFSM per run; the test module filters
  them.
- mypy: pycufsm ships `py.typed`, so the override `pycufsm.*` is not enough on its own. `solver.py`
  uses `cast(Any, {})` for an empty `Sect_Props` and one `type: ignore[attr-defined]` (the module
  `pycufsm.solve.analysis` does not export the name `analysis`).
- Licence: `pycufsm-0.2.0.dist-info/licenses/LICENSE` is the Academic Free License 3.0 text. It has no
  copyright holder line; the notices are in the source ("Originally developed for MATLAB by Benjamin
  Schafer PhD et al. Ported to Python by Brooks Smith MEng"). AFL 3.0 requires copies to keep the
  copyright and attribution notices and allows use under another licence for derivative works. We
  only depend on the package and do not copy its files. README has a "Third-party software" section.

## The calls used

All in `solver.py`, the only module that imports pycufsm.

Signature curve, for all half-wavelengths in one call:

```python
from pycufsm.fsm import strip
signature, curve, shapes = strip(
    props=np.array([[0, E, E, nu, nu, E / (2 * (1 + nu))]]),        # one isotropic material
    nodes=np.array([[i, x, y, 1, 1, 1, 1, stress_i], ...]),         # old CUFSM format
    elements=np.array([[k, i, j, t, 0], ...]),                       # one row per strip
    lengths=np.array(half_wavelengths),
    springs=np.array([]), constraints=np.array([]),
    GBT_con={"glob": [0], "dist": [0], "local": [0], "other": [0],  # no mode selected: plain FSM
             "o_space": 1, "norm": 1, "couple": 1, "orth": 1},
    B_C="S-S",
    m_all=np.ones((len(lengths), 1)),                                # m = 1: lengths are half-waves
    n_eigs=1,
    sect_props={},                                                   # not needed without cFSM
)
```

- `signature[k]` is the lowest load factor at half-wavelength k. `shapes[k, 0, :]` is that mode.
  `strip_new` is not used: it builds one polyline per element and cannot describe a junction.
- Nodes and node stresses: stress is positive in compression. Columns 3 to 6 of a node are the
  restraint flags (1 free, 0 held): section x, section y, along the member, twist. Held node of an
  outstand: columns 3 and 4 set to 0 (column 4 alone gives the same values).
- Boundary condition `"S-S"` with m = 1 (sinusoidal in the member direction).
- Degree of freedom order of a mode vector (length 4n): `[u1 v1 u2 v2 ... un vn, w1 q1 ... wn qn]`
  with u along the section x, w along the section y, v along the member and q the twist (the old
  "classify" docstring and the plotting code in the package agree on this). `solve_signature` returns
  them as `(dx, dy, dz, twist)` per node, the largest entry of the mode equal to 1.
- `fsm.strip_new`, `fsm.signature_ss` and `solve.cfsm.classify` were not used. `classify` cannot be
  called with the output of `strip` (it indexes a 2D array of shapes with the wrong layout, and its
  uncoupled branch uses floats as indices).

Classification (our own loop around pyCUFSM's cFSM routines, as `strip` does for constrained
analyses):

1. `cfsm.base_properties`, `cfsm.mode_constr`, `cfsm.y_dofs` once per section, with stress 1 at every
   node and `sect_props = cutwp.prop2(coord, ends)`.
2. For each half-wavelength: `cfsm.base_column` (natural base vectors), then `cfsm.base_update` with
   `GBT_con = {"o_space": 1, "norm": 1, "couple": 1, "orth": 1}`: ST basis, vector norm, uncoupled,
   natural (not orthogonalised).
3. `np.linalg.lstsq(base, mode)` gives the coefficients on the 4n base vectors. The columns are
   ordered G, D, L, O. The share of a class is the Euclidean norm of its coefficients divided by the
   sum of the four norms (CUFSM's and pyCUFSM's `mode_class` definition, L2 norm per class, L1
   across classes). The four shares sum to 1 by construction.
4. Other settings (norm 2 or 3 strain energy and work, orth 2 or 3, o_space 2, 3, 4) all raise errors
   in pyCUFSM 0.2.0 (`m_a` type errors from the Cython core, float slice indices).

## Values against the targets (signature curve, six strips per plate)

E 200 000, nu 0.3. k is sigma_cr b^2 12 (1 - nu^2) / (pi^2 E t^2). Minima refined by golden-section
search (`tests/test_buckling_spike.py`).

| Case | Target | pyCUFSM | Difference |
|---|---|---|---|
| Internal plate, square tube 100 x 100, t 1, l = 100 | k = 4.00 (0.5 %) | k = 3.9989 | -0.03 % |
| Outstand b 100, t 1, held edge, l = 500 | 0.4642 (formula 0.465) | 0.4642 | 0 |
| Outstand, l = 2000 | 0.4280 (formula 0.4275) | 0.4280 | 0 |
| Outstand, l = 10 000 | 0.4256 (formula 0.4251) | 0.4256 | 0 |
| I-section 300 x 200 x 4 x 6 compression | 209.2 at about 231 | 209.18 at 230.6 | -0.01 % |
| Same, major-axis bending | 388.3 at about 367 | 388.29 at 366.9 | 0 |
| Stocky I 200 x 200 x 9 x 15 compression | 2087 at about 405 | 2087.05 at 404.8 | 0 |
| I-section, l = 10 000, minor-axis Euler | pi^2 E I_z / (A l^2) = 44.159 | 44.228 | +0.16 % |
| Lipped channel 200 x 75 x 20 x 1.5, local | 56.9 at about 155 | 56.83 at 154.6 | -0.12 % |
| Lipped channel, distortional | 141.4 at about 810 | 141.22 at 809.6 | -0.13 % |
| I-section, 6 against 12 strips | within 0.5 % | 209.175 / 209.114 | 0.03 % |
| Lipped channel, 6 against 12 strips | within 0.5 % | 56.833 / 56.822 | 0.02 % |

For the I-section both minima agree with the prototype to the digit shown. After the first minimum
the curve at l = 20 000 mm is 11.07 (I-section compression), still falling towards the Euler value.

## Mode shares (cFSM, as implemented in `_classify`)

Lipped channel 200 x 75 x 20 x 1.5, compression (open, unbranched, so it runs):

| l (mm) | G | D | L | O | Dominant |
|---|---|---|---|---|---|
| 155 (local minimum) | 0.05 | 0.05 | 0.54 | 0.36 | L |
| 810 (distortional minimum) | 0.37 | 0.47 | 0.10 | 0.06 | D (G close) |
| 5000 | 0.39 | 0.41 | 0.15 | 0.04 | D and G equal (global expected) |

The "other" share of 0.36 in a local mode is large (a pure local mode has no shear or transverse
extension in cFSM, but the real mode does) and the global mode at 5000 mm is not dominantly G. Both
suggest the shares of this port are not trustworthy even where they run.

Square tube, l = 100 mm: G 0.00, D 0.00, L 0.21, O 0.79 (closed section: not meaningful).

I-section 300 x 200 x 4 x 6 (the target of item 3): **no share can be obtained.** What happens:

1. `cfsm.mode_constr` -> `constr_yu_yd` (the routine for nodes with three or more adjacent
   meta-elements) fails three times in a row in pyCUFSM 0.2.0, all from an incomplete port of the
   MATLAB code:
   - `range(1, m_node[4])` with a float (`TypeError`);
   - `rud[0, 1]` on a one-dimensional array (`IndexError`);
   - `np.nonzero(...)` used as a truth value and iterated as if it returned a vector
     (`ValueError`).
2. With those three lines corrected in a scratch copy, the run continues and `base_properties` reports
   6 main nodes, 36 local modes and 0 distortional modes (an I-section has distortional modes in
   Adany's theory), and the base is singular (`SVD did not converge`). So the junction handling is
   wrong in more than those lines, and a patch is not enough.

### I-section mode, from the displacements (not from cFSM)

Local minimum, l = 230.6 mm: the web buckles in a single half-wave (in-plane displacement 1 at mid
height, 0.82 and 0.37 at the quarter points, zero at the junctions) and each flange outstand moves
as a rigid plate rotating about its junction (tip displacement 0.225, linear along the flange, no
flange bending, junction translation 0.001, junction twist 0.003). So the first minimum is web
local buckling with the flanges rotating as rigid outstands: the flange tip is a main node that
moves, which in Adany and Schafer's definition is partly distortional. That is the effect the
section 4g text expected, but its size cannot be quantified without a working cFSM. The mode is not
a flange-outstand mode, and the web plate route (139.5 N/mm2, k 4) against 209.2 N/mm2 differ because
the flanges restrain the web (as the plan says), not because of the flange.

## Speed

Lipped channel, 5 plates, 6 strips each (31 nodes, 124 degrees of freedom), 80 half-wavelengths
(20 to 10 000 mm, log spaced), 18-core Linux machine, three runs each:

| | default threads | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` |
|---|---|---|
| Signature only | 1.44 to 1.50 s (about 18 ms per length) | 1.42 to 1.58 s |
| Signature and classification (channel, works) | 2.8 to 5.2 s | 1.9 to 2.1 s |

- The prototype's 85 ms against 6 ms per small eigen solve was not seen in the signature solve (the
  scipy `eig` of the 124 x 124 pair is not threaded in a way that hurts here). The thread effect is
  visible in the classification (two to three times slower with threads, and variable).
- The solve itself is about five times slower than the 0.3 s per run that section 4g assumed (1.5 s
  for 80 lengths). The cache keyed by the inputs matters; a first run of about 1.5 s needs the
  "calculating" state. A coarser first pass (40 lengths) and refinement of the minima only would
  bring it to about 0.8 s.
- If the engine is built on pyCUFSM, set both variables in the API process before NumPy loads.

## Other unexpected points

- `Warning: No valid eigenvalues found ...` is printed by pyCUFSM (print, not warnings) if no
  eigenvalue passes its filters. The filters drop eigenvalues above 1e6 and below 1e-12 silently.
- pyCUFSM computes all eigenpairs (full generalised `scipy.linalg.eig`) whatever `n_eigs` is; asking
  for one mode saves nothing.
- The test `test_i_section_cannot_be_classified_by_pycufsm` records the failure: when it fails,
  pyCUFSM has been fixed and this spike must be repeated.
