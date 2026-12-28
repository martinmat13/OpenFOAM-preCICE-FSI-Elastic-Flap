# Computational Methodology

## 1. Participant partition

The model is partitioned. There is no monolithic fluid-structure matrix.

| Participant | Solver | Main unknowns | Interface action |
|---|---|---|---|
| Fluid | OpenFOAM `pimpleFoam` | $\mathbf{u}_f,p$ | Writes `Force`, reads `Displacement` |
| Solid | CalculiX `ccx_preCICE` | $\mathbf{d}_s$ | Reads `Force`, writes `Displacement` |
| Coupling | preCICE | Interface data and time-window synchronization | Maps force/displacement and checks convergence |

## 2. Fluid discretization

The fluid domain is meshed with `blockMesh` using five hexahedral blocks.

The resulting mesh is:

- 5828 points;
- 2790 hexahedral cells;
- 11283 faces;
- 5457 internal faces;
- 2 non-empty geometric directions;
- bounding box from $(-3,0,0)$ to $(3,4,1)$.

The front and back patches are `empty`, making the 3-D mesh a unit-depth
two-dimensional simulation.

The numerical choices in `fvSchemes` are:

- Euler first-order time derivative;
- Gauss linear gradient;
- bounded Gauss upwind for `div(phi,U)`;
- corrected Gauss linear laplacian;
- linear interpolation;
- corrected surface-normal gradients.

The pressure equation uses PCG with DIC preconditioning. Velocity and mesh
displacement use smoothSolver with symmetric Gauss-Seidel. PIMPLE uses four
pressure correctors and one non-orthogonal corrector.

## 3. Structural discretization

The CalculiX input includes the mesh `all.msh`, the fixed node set
`fix1_beam.nam`, and the interface node set `interface_beam.nam`.

The adapter reports:

- 1470 nodes;
- 244 elements;
- 3660 equations;
- 756 boundary-constrained degrees of freedom.

The structure is solved with the geometrically linear CalculiX direct-dynamic
step.

## 4. Time integration

The preCICE time-window size is 0.01 s and the maximum time is 5 s. This gives
500 nominal time windows.

OpenFOAM writes its fields every 0.1 s. CalculiX and preCICE advance over the
same time window. The adapter records the structural watchpoint at the flap tip.

## 5. Coupling sequence

Within each time window:

1. preCICE initializes the participants and meshes.
2. OpenFOAM advances one time window.
3. OpenFOAM computes and writes interface force.
4. preCICE conservatively maps force to the solid mesh.
5. CalculiX reads force and solves the structural step.
6. CalculiX writes displacement.
7. preCICE consistently maps displacement to the fluid mesh.
8. preCICE evaluates force/displacement convergence.
9. If converged, both participants advance the time window.
10. Otherwise, IQN-ILS accelerates and the participants sub-iterate.

## 6. Boundary conditions

### Fluid

- inlet: fixed velocity $(10,0,0)$ m/s;
- outlet: fixed gauge pressure 0;
- flap: moving wall velocity;
- upper/lower walls: no-slip;
- front/back: empty.

### Solid

- base node set `Nfix1`: translations 1–3 fixed;
- interface node set `Nsurface`: coupled force and displacement;
- no pressure load is added directly inside `flap.inp` because force comes from
  preCICE.

## 7. Verified execution

The actual run used:

- OpenFOAM v2512;
- preCICE v3.5.0;
- OpenFOAM-preCICE adapter v1.4.0;
- CalculiX-preCICE adapter v2.20.2;
- CalculiX/ccx 2.20;
- Ubuntu 24.04, Open MPI 4.1.6.

The run completed all 500 time windows and reached final time 5 s.

## 8. Implementation

The project uses two wrapper scripts.

`scripts/run-fluid.sh`:

1. locates the project root relative to the script;
2. checks for `blockMesh` and `pimpleFoam`;
3. enters the OpenFOAM participant directory;
4. runs `blockMesh`;
5. runs `checkMesh`;
6. invokes the tutorial `run.sh`.

`scripts/run-solid.sh`:

1. locates the project root;
2. checks for `ccx` and `ccx_preCICE`;
3. enters the CalculiX participant directory;
4. runs:

```bash
ccx_preCICE -i flap -precice-participant Solid
```

The argument `-i flap` selects `flap.inp` as the base name of the CalculiX input.
The argument `-precice-participant Solid` selects the `Solid` participant name
declared in `precice-config.xml` and `config.yml`.

`scripts/plot-tip.py`:

1. opens `precice-Solid-watchpoint-Flap-Tip.log`;
2. ignores comments and non-numeric lines;
3. assumes preCICE column 1 is time and column 4 is x-displacement;
4. writes `flap-tip-displacement.csv`;
5. writes `flap-tip-displacement.png`.

The plot script intentionally exits without writing results if the coupled
watchpoint does not exist. It does not create synthetic FSI data.
