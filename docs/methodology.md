# Computational Methodology

## 1. Participant partition

The model is partitioned. There is no monolithic fluid-structure matrix.

| Participant | Solver | Main unknowns | Interface action |
|---|---|---|---|
| Fluid | OpenFOAM `pimpleFoam` | $\mathbf{u}_f,p$ | Writes `Force`, reads `Displacement` |
| Solid | CalculiX `ccx_preCICE` | $\mathbf{d}_s$ | Reads `Force`, writes `Displacement` |
| Coupling | preCICE | Interface data and time-window synchronization | Maps force/displacement and checks convergence |

## 1.1 Complete program flow

The following flowchart covers startup, communication, one coupling
time window, a converged end state, and plotting.

![Complete FSI project flow](flowcharts/project-overview.svg)

## 1.2 What starts during participant startup

Both terminal commands are independent processes. They do not contain a direct
function call to each other. Their communication is mediated only by preCICE.

### Fluid startup

1. `scripts/run-fluid.sh` locates the project and verifies `blockMesh` and
   `pimpleFoam`.
2. The script enters `fluid-openfoam/`, creates `constant/polyMesh` with
   `blockMesh`, and validates it with `checkMesh`.
3. `fluid-openfoam/run.sh` loads the participant log helper and starts
   `pimpleFoam`.
4. `controlDict` loads the preCICE function object, and `preciceDict` defines
   the `Fluid` participant and `Fluid-Mesh` interface.
5. The fluid process connects to preCICE and waits for the solid participant.

### Solid startup

1. `scripts/run-solid.sh` verifies `ccx` and `ccx_preCICE`.
2. The script enters `solid-calculix/` and starts:
   `ccx_preCICE -i flap -precice-participant Solid`.
3. CalculiX reads `flap.inp`, `all.msh`, `fix1_beam.nam`, and
   `interface_beam.nam`.
4. The adapter reads `config.yml`, identifies the `Solid` participant, and
   connects to preCICE.

### preCICE startup

The XML file is loaded by both adapters. preCICE matches the participants,
meshes, and data names, then opens the socket pair. The adapter configuration
must use the exact names `Fluid`, `Solid`, `Fluid-Mesh`, `Solid-Mesh`,
`Force`, and `Displacement`.

## 1.3 Communication order in detail

There are three communication routes in the project:

| Route | Method | Purpose |
|---|---|---|
| Fluid to preCICE | OpenFOAM preCICE function object/API | Export interface force and import displacement |
| Solid to preCICE | CalculiX preCICE adapter/API | Import interface force and export displacement |
| preCICE to preCICE peer | `m2n:sockets` | Exchange data and synchronization decisions |

The participant communication is not a file exchange. The fluid and solid
processes communicate through network sockets. The preCICE XML file defines
these exchanged values:

![preCICE force and displacement mapping](flowcharts/data-mapping.svg)

Conservative mapping preserves or closely conserves the interface load. It is
used for force because local fluid force should become solid traction/nodal
force without losing the total load. Consistent mapping interpolates solid
displacement to the fluid boundary. It is used for displacement because the
fluid mesh needs the same geometric deformation.

## 1.4 One implicit sub-iteration

Within a time window, "sub-iteration" means that the fluid and solid solve
again with a new interface estimate. The window does not end after one pair of
solutions unless both convergence measures pass.

![One implicit coupling sub-iteration](flowcharts/coupling-cycle.svg)

The `50` limit protects against endless coupling if the solution does not
converge. The IQN-ILS acceleration does not replace the two solver calculations;
it predicts the next interface force/displacement state from previous
iterations. `QR2` filtering, 50% initial relaxation, 100 retained iterations,
and 15 reused time windows are the settings supplied in the preCICE XML.

## 1.5 Time-step evolution

There are two related time concepts:

| Time concept | Value | Meaning |
|---|---|---|
| preCICE coupling window | 0.01 s | Both participants exchange and commit interface data |
| OpenFOAM `deltaT` | 0.01 s | Fluid base time increment |
| CalculiX step increment | 0.01 s initial step | Solid solver dynamic step |
| OpenFOAM field writing | every 0.1 s | How often output folders are written |
| preCICE maximum time | 5 s | Simulation stop time |
| Nominal coupling windows | 500 | $5 / 0.01$ |

The 500 windows are nominal. Implicit sub-iterations occur inside each window
and do not create additional 0.01 s physical time advances. A window advances
only after preCICE observes convergence.

The following graphic separates physical coupling windows from repeated
sub-iterations and field-output reporting:

![FSI time-window and sub-iteration evolution](flowcharts/time-evolution.svg)

## 1.6 Internal fluid step in each sub-iteration

OpenFOAM does not directly solve a standalone wall-domain problem. Before
the interface exchange, `pimpleFoam` uses the current flap displacement to
calculate the fluid solution for the window.

![One implicit coupling sub-iteration](flowcharts/coupling-cycle.svg)

The mesh-motion equation propagates displacement away from the interface.
`quadratic inverseDistance (flap)` gives points near the flap the largest
dependency on the flap displacement. The inlet and outlet boundary portions
remain fixed or receive the specified boundary behavior, while the moving flap
drives local mesh deformation.

The PIMPLE settings combine transient operator splitting with pressure
correction:

- `momentumPredictor true` computes the velocity predictor first;
- `nCorrectors 4` corrects pressure and velocity repeatedly;
- `nNonOrthogonalCorrectors 1` adds the mesh-quality correction;
- `consistent true` uses consistent PIMPLE pressure treatment;
- `correctPhi true` updates face flux after pressure correction;
- `nOuterCorrectors 1` means each coupling sub-iteration uses one main PIMPLE
  outer cycle.

## 1.7 Internal solid step in each sub-iteration

CalculiX uses the force estimate received by the adapter for the current
structural step.

The solid side follows the second half of the same cycle graphic:
force is applied to `Nsurface`, the direct-dynamic step is solved, and updated
`Nsurface` displacement is written back to preCICE.

The exact force/displacement loop uses the adapter so that the fluid and solid
can be in separate processes. No pressure load is defined directly in
`flap.inp` for the coupled surface; preCICE supplies the force. The initial
`CLOAD` entries are zero placeholders and are replaced or used by the adapter
through the coupled execution.

## 1.8 Convergence decision

preCICE checks two relative convergence measures on the solid mesh:

The two checks are shown in the coupling-cycle graphic:

1. compare relative displacement change with the `5e-3` limit;
2. compare relative force change with the `5e-3` limit;
3. advance the window only when both checks pass.

A value is passed only when both comparisons pass. This is a relative criterion,
not a requirement that every displacement and force component equals the
previous value exactly. Convergence residuals can be viewed in
`precice-Solid-convergence.log` and solver activity can be viewed in
`precice-Solid-iterations.log`.

If the window reaches 50 sub-iterations without passing, the run stops with the
coupling result rather than silently advancing a non-converged 0.01 s window.

## 1.9 Mesh and data ownership

The project uses partitioned meshes and therefore has two coordinate
representations:

| Item | Owner | Location |
|---|---|---|
| Fluid face-center interface | OpenFOAM adapter | `Fluid-Mesh` |
| Solid surface nodes | CalculiX adapter | `Solid-Mesh` |
| Coupled force | preCICE | Mapped onto `Solid-Mesh` for the solid |
| Coupled displacement | preCICE | Mapped onto `Fluid-Mesh` for the fluid |

![Fluid and solid mesh ownership with preCICE mapping](flowcharts/data-mapping.svg)

The use of 2-D coupling geometry does not remove the actual 3-D OpenFOAM mesh
depth or CalculiX coordinates. Instead, it tells preCICE how to interpret the
interface in this reduced configuration. The front/back empty faces reduce the
fluid problem to unit-depth 2-D behavior; the solid out-of-plane coordinate is
constrained to keep the structural result 2-D.

## 1.10 Complete file and process flow

The project-overview graphic shows the same relationship from a runtime
perspective. The detailed file connection is:

| Source files | Starts | Produces |
|---|---|---|
| `fluid-openfoam/0/*`, `constant/*`, `system/*`, `preciceDict` | `blockMesh` and `pimpleFoam` | Velocity, pressure, flux, point displacement, fluid logs |
| `precice-config.xml` | Both preCICE adapters | Mesh setup, mapping, sockets, convergence, and acceleration |
| `solid-calculix/flap.inp`, `all.msh`, `*.nam`, `config.yml` | `ccx_preCICE` | Structural displacement, force solution, `flap.frd`, and solver logs |
| `precice-Solid-watchpoint-Flap-Tip.log` | `scripts/plot-tip.py` | `flap-tip-displacement.csv` and `flap-tip-displacement.png` |

Generated data flow:

- OpenFOAM fields and CalculiX results are solver outputs.
- preCICE and adapter logs describe coupling, iterations, convergence, and timing.
- The flap-tip watchpoint stores accepted-time displacement samples.
- `scripts/plot-tip.py` converts the watchpoint into a CSV table and PNG graph.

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
