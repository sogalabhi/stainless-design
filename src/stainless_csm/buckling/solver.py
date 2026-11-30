"""Finite strip buckling of a thin-walled section, through pyCUFSM (EN 1993-1-4:2025 B.5.2(2)).

This is the only module that imports pycufsm. The interface is neutral (plain dataclasses and
numpy arrays), so the solver can be swapped for another one.

Conventions
-----------
- Nodes are plate centreline points ``(x, y)`` in mm. Elements are strips ``(i, j, t)``: node
  indices and thickness in mm. A node may be shared by any number of strips.
- A node may be held against displacement in the section plane (a simply supported long edge); its
  rotation and its displacement along the member stay free.
- Stress is positive in compression, in N/mm2. The load factor is the multiplier on that stress
  pattern, so with 1 N/mm2 at a reference fibre the load factor is the critical stress there.
- Boundary condition at the loaded ends: simply supported (``S-S``), one longitudinal term m = 1, so
  each requested length is a half-wavelength.
- Mode classification follows Adany and Schafer (cFSM): the buckled shape is projected onto the
  natural base vectors of the global (G), distortional (D), local (L) and other (O) spaces. The base
  is the ST basis, vector-normalised, uncoupled, natural (not orthogonalised). The share of a space
  is the Euclidean norm of its coefficients divided by the sum of the four norms (the definition in
  CUFSM and pyCUFSM's own ``mode_class``). The four shares sum to 1.
"""

from __future__ import annotations

import importlib.metadata
from dataclasses import dataclass
from typing import Any, Literal, cast

import numpy as np
from numpy.typing import NDArray
from pycufsm._types import GBT_Con
from pycufsm.fsm import strip
from pycufsm.pre import cutwp
from pycufsm.solve import cfsm
from pycufsm.solve.analysis import analysis  # type: ignore[attr-defined]

FloatArray = NDArray[np.float64]

SOLVER_NAME = "pyCUFSM"


def solver_version() -> str:
    """Installed pyCUFSM version, for the trace."""
    return importlib.metadata.version("pycufsm")


@dataclass(frozen=True)
class StripSection:
    """A section as strips: centreline nodes, strips and the stress at each node."""

    nodes: tuple[tuple[float, float], ...]
    elements: tuple[tuple[int, int, float], ...]
    stresses: tuple[float, ...]
    # Nodes held against displacement in the section plane (a simply supported long edge).
    held: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        if len(self.stresses) != len(self.nodes):
            raise ValueError("one stress per node is needed")
        if any(not 0 <= k < len(self.nodes) for k in self.held):
            raise ValueError("a held node does not exist")
        for i, j, t in self.elements:
            if not (0 <= i < len(self.nodes) and 0 <= j < len(self.nodes)) or i == j:
                raise ValueError(f"strip ({i}, {j}) refers to a missing or repeated node")
            if t <= 0.0:
                raise ValueError("strip thickness must be positive")


@dataclass(frozen=True)
class SignatureResult:
    """Signature curve and the first mode at every half-wavelength.

    load_factors: shape (n_lengths,), the lowest load factor at each half-wavelength.
    shares: shape (n_lengths, 4), the shares G, D, L, O of that mode (each row sums to 1), or None
        when classification was not requested.
    shapes: shape (n_lengths, n_nodes, 4), nodal displacements (dx, dy, dz, twist) of that mode:
        dx and dy in the section plane (the node coordinates), dz along the member, twist about the
        member axis. The largest entry of the mode is 1 (its other entries are relative to it).
    """

    half_wavelengths: FloatArray
    load_factors: FloatArray
    shares: FloatArray | None
    shapes: FloatArray


class SolverError(RuntimeError):
    """The finite strip solve or the classification failed."""


def _gbt_config(*, select_modes: bool) -> GBT_Con:
    """cFSM options: ST basis (o_space 1), vector norm (norm 1), uncoupled (couple 1), natural basis
    (orth 1). With ``select_modes`` False no mode is selected, so pyCUFSM runs the unconstrained
    analysis (the signature curve); True is for the base vectors of the classification."""
    flag: list[Literal[0, 1]] = [1] if select_modes else [0]
    return {
        "glob": flag,
        "dist": flag,
        "local": flag,
        "other": flag,
        "o_space": 1,
        "norm": 1,
        "couple": 1,
        "orth": 1,
    }


def _arrays(
    section: StripSection, young: float, poisson: float
) -> tuple[FloatArray, FloatArray, FloatArray]:
    props = np.array([[0, young, young, poisson, poisson, young / (2.0 * (1.0 + poisson))]])
    nodes = np.array(
        [
            [i, x, y, 1, 1, 1, 1, s]
            for i, ((x, y), s) in enumerate(zip(section.nodes, section.stresses, strict=True))
        ],
        dtype=float,
    )
    for k in section.held:
        nodes[k, 3] = 0  # displacement along the section x held
        nodes[k, 4] = 0  # displacement along the section y held
    elements = np.array(
        [[k, i, j, t, 0] for k, (i, j, t) in enumerate(section.elements)], dtype=float
    )
    return props, nodes, elements


def _classify(
    props: FloatArray,
    nodes: FloatArray,
    elements: FloatArray,
    lengths: FloatArray,
    shapes: FloatArray,
) -> FloatArray:
    """Shares (G, D, L, O) of the first mode at each length, from pyCUFSM's cFSM base vectors."""
    gbt = _gbt_config(select_modes=True)
    n_nodes = len(nodes)
    n_dof = 4 * n_nodes
    m_a = np.array([1])
    coords = nodes[:, 1:3]
    ends = np.array([[int(e[1]), int(e[2]), e[3]] for e in elements])
    sect_props = cutwp.prop2(coord=coords, ends=ends)

    el_props = analysis.elem_prop(nodes=nodes, elements=elements)
    nodes_base = nodes.copy()
    nodes_base[:, 7] = 1.0
    (
        main_nodes,
        meta_elements,
        node_props,
        n_main,
        n_corner,
        n_sub,
        n_dist,
        n_local,
        dof_perm,
    ) = cfsm.base_properties(nodes=nodes_base, elements=elements)
    r_x, r_z, r_yd, r_ys, r_ud = cfsm.mode_constr(
        nodes=nodes_base,
        elements=elements,
        node_props=node_props,
        main_nodes=main_nodes,
        meta_elements=meta_elements,
    )
    d_y, n_glob = cfsm.y_dofs(
        nodes=nodes_base,
        elements=elements,
        main_nodes=main_nodes,
        n_main_nodes=n_main,
        n_dist_modes=n_dist,
        r_yd=r_yd,
        r_ud=r_ud,
        sect_props=sect_props,
        el_props=el_props,
    )
    bounds = np.cumsum([0, n_glob, n_dist, n_local, n_dof - n_glob - n_dist - n_local])
    shares = np.zeros((len(lengths), 4))
    for k, length in enumerate(lengths):
        b_nat = cfsm.base_column(
            nodes_base=nodes_base,
            elements=elements,
            props=props,
            length=float(length),
            B_C="S-S",
            m_a=m_a,
            el_props=el_props,
            node_props=node_props,
            n_main_nodes=n_main,
            n_corner_nodes=n_corner,
            n_sub_nodes=n_sub,
            n_global_modes=n_glob,
            n_dist_modes=n_dist,
            n_local_modes=n_local,
            dof_perm=dof_perm,
            r_x=r_x,
            r_z=r_z,
            r_ys=r_ys,
            d_y=d_y,
        )
        base = cfsm.base_update(
            GBT_con=gbt,
            b_v_l=b_nat,
            length=float(length),
            m_a=m_a,
            nodes=nodes,
            elements=elements,
            props=props,
            n_global_modes=n_glob,
            n_dist_modes=n_dist,
            n_local_modes=n_local,
            B_C="S-S",
            el_props=el_props,
        )
        coeff = np.linalg.lstsq(base, shapes[k, 0, :], rcond=None)[0]
        norms = np.array(
            [np.linalg.norm(coeff[bounds[s] : bounds[s + 1]]) for s in range(4)], dtype=float
        )
        total = norms.sum()
        if total <= 0.0:
            raise SolverError("mode classification found a zero displacement")
        shares[k] = norms / total
    return shares


def solve_signature(
    section: StripSection,
    young: float,
    poisson: float,
    half_wavelengths: FloatArray | list[float],
    *,
    classify: bool = True,
) -> SignatureResult:
    """Signature curve of a section: the lowest load factor at each half-wavelength.

    Only the first mode at each half-wavelength is returned (and classified), which is what the
    signature curve needs.
    """
    lengths = np.asarray(half_wavelengths, dtype=float)
    if lengths.ndim != 1 or lengths.size == 0 or np.any(lengths <= 0.0):
        raise ValueError("half-wavelengths must be a non-empty list of positive values")
    props, nodes, elements = _arrays(section, young, poisson)
    try:
        signature, _curve, shapes = strip(
            props=props,
            nodes=nodes,
            elements=elements,
            lengths=lengths,
            springs=np.array([]),
            constraints=np.array([]),
            GBT_con=_gbt_config(select_modes=False),
            B_C="S-S",
            m_all=np.ones((len(lengths), 1)),
            n_eigs=1,
            sect_props=cast(Any, {}),
        )
    except Exception as exc:  # pycufsm raises plain numpy / linalg errors
        raise SolverError(f"pyCUFSM could not solve the section: {exc}") from exc
    if np.any(signature <= 0.0):
        raise SolverError("pyCUFSM found no positive load factor at some half-wavelength")
    first = shapes[:, 0:1, :]
    shares = None
    if classify:
        try:
            shares = _classify(props, nodes, elements, lengths, first)
        except Exception as exc:  # pycufsm's cFSM code fails on junctions and closed sections
            raise SolverError(
                f"pyCUFSM could not classify the modes of this section: {exc!r}"
            ) from exc
    n = len(section.nodes)
    # pyCUFSM orders the degrees of freedom as [u1 v1 u2 v2 ... un vn, w1 q1 w2 q2 ... wn qn]:
    # u along the section x, w along the section y, v along the member, q the twist.
    raw = first[:, 0, :]
    disp = np.stack(
        [raw[:, 0 : 2 * n : 2], raw[:, 2 * n :: 2], raw[:, 1 : 2 * n : 2], raw[:, 2 * n + 1 :: 2]],
        axis=-1,
    )
    return SignatureResult(
        half_wavelengths=lengths,
        load_factors=np.asarray(signature, dtype=float),
        shares=shares,
        shapes=disp,
    )
