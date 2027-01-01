# Implementation and Input-File Reference

This page explains every source file that controls the perpendicular-flap
fluid-structure interaction (FSI) case. It is written as a practical guide:
first see what the file does, then use the detailed sections to change settings
without confusing one solver for another.

The [computational methodology](methodology.md) contains the complete startup,
communication, coupling, time-window, sub-iteration, mesh-motion, convergence,
and output flowcharts.

## 1. The three parts of the case

The coupled run has three components:

| Component | Software | Main job | Folder |
|---|---|---|---|
| Fluid | OpenFOAM `pimpleFoam` | Calculates velocity and pressure around the flap. | `fluid-openfoam/` |
| Solid | CalculiX `ccx_preCICE` | Calculates how the flap bends. | `solid-calculix/` |
| Coupler | preCICE | Synchronizes the two programs, transfers data, and checks convergence. | `precice-config.xml` |

The fluid and solid solve separate problems. preCICE exchanges two sets of
interface values:

1. The fluid sends force to the flap.
2. The solid sends displacement back to the fluid.

The updated displacement moves the OpenFOAM mesh. The updated force moves the
CalculiX model. This exchange repeats until both sides agree, then the next
time window starts.

## 2. Complete case tree

```text
cases/reference_perpendicular_flap/
├── precice-config.xml
├── fluid-openfoam/
│   ├── 0/
│   │   ├── U
│   │   ├── p
│   │   ├── phi
│   │   └── pointDisplacement
│   ├── constant/
│   │   ├── dynamicMeshDict
│   │   ├── transportProperties
│   │   └── turbulenceProperties
│   ├── system/
│   │   ├── blockMeshDict
│   │   ├── controlDict
│   │   ├── decomposeParDict
│   │   ├── fvSchemes
│   │   ├── fvSolution
│   │   └── preciceDict
│   └── run.sh
├── solid-calculix/
│   ├── all.msh
│   ├── config.yml
│   ├── fix1_beam.nam
│   ├── interface_beam.nam
│   ├── flap.inp
│   └── run.sh
└── tools/
    ├── log.sh
    └── run-openfoam.sh
```

Generated files are not source inputs. Examples include OpenFOAM time folders,
CalculiX `.frd`, `.dat`, `.sta`, and `.cvg` files, preCICE logs, and the plot
outputs at the project root. Their contents and purpose are described in the
[solver output guide](results.md#files-created-by-a-solver-run). Use
`./clean.sh --dry-run` to inspect cleanup, then `./clean.sh` to remove them.

## 3. preCICE configuration

### `precice-config.xml`

This is the central coupling configuration. It is used by both participants.
It defines which data exists, which meshes receive it, how participants
communicate, and how one time window is advanced.

#### Coupled data

```xml
<data:vector name="Force" />
<data:vector name="Displacement" />
```

Both values are 3-component vectors. `Force` contains force per area or force
values as configured by the adapters; `Displacement` contains the movement of
interface points in the x, y, and z directions.

#### Participant meshes

The fluid and solid use different meshes:

- `Fluid-Mesh` is the OpenFOAM flap boundary.
- `Solid-Mesh` is the CalculiX flap surface and nodes.

The preCICE entry `dimensions="2"` means the coupling geometry is modeled in
two dimensions. The actual structural mesh is in 3-D coordinates, but this case
keeps one in-plane dimension and constrains z motion.

#### Fluid participant

```xml
<participant name="Fluid">
  <provide-mesh name="Fluid-Mesh" />
  <receive-mesh name="Solid-Mesh" from="Solid" />
  <write-data name="Force" mesh="Fluid-Mesh" />
  <read-data name="Displacement" mesh="Fluid-Mesh" />
</participant>
```

The fluid participant provides points for force, receives the solid mesh for
mapping, writes force to preCICE, and reads solid displacement.

The opposite solid participant:

- provides `Solid-Mesh`;
- reads `Force`;
- writes `Displacement`;
- records a watchpoint at the flap tip.

The watchpoint is at $(x,y)=(0,1)$ and produces
`precice-Solid-watchpoint-Flap-Tip.log`.

#### Mapping force and displacement

Force is mapped from fluid face centers to solid nodes conservatively. This
helps preserve the total interface load:

```xml
<mapping:rbf direction="write"
            from="Fluid-Mesh"
            to="Solid-Mesh"
            constraint="conservative">
```

Displacement is mapped from solid nodes to fluid points consistently:

```xml
<mapping:rbf direction="read"
            from="Solid-Mesh"
            to="Fluid-Mesh"
            constraint="consistent">
```

Both mappings use a compact polynomial C6 radial basis function with support
radius `1`. Increasing or decreasing this radius changes how strongly nearby
points influence each other.

#### Communication

`m2n:sockets` creates the network connection. `acceptor="Fluid"` means the Fluid
participant starts the socket as the accepting side. `connector="Solid"` means
the Solid participant connects to it. `exchange-directory=".."` is interpreted
relative to the participant process and lets preCICE find a shared setup.

#### Coupling time and convergence

The parallel-implicit scheme:

- advances in 0.01 s windows;
- stops at 5 s;
- permits at most 50 sub-iterations per window;
- considers force and displacement converged below 0.5% relative change;
- uses IQN-ILS to accelerate repeated interface solves.

`relative-convergence-measure limit="5e-3"` is the value 0.005, or 0.5%.
IQN-ILS combines previous interface iterations; `initial-relaxation="0.5"` starts
with 50% of the proposed displacement/force update.

## 4. OpenFOAM fluid files

OpenFOAM reads files below `fluid-openfoam/`. The `0` folder is the initial
state, `constant` describes material and mesh motion, and `system` controls the
solver and mesh.

### `fluid-openfoam/0/U`

`U` is the velocity vector field. Each component is in m/s.

- `internalField uniform (10 0 0)` gives the initial fluid velocity +10 m/s in
  the x direction.
- `inlet` fixes the inlet velocity.
- `outlet` lets velocity leave by zero-gradient conditions.
- `flap` uses `movingWallVelocity`, so the flap velocity follows the moving mesh.
- `upperWall` and `lowerWall` use `noSlip`.
- `frontAndBack` use `empty`, reducing the unit-depth 3-D mesh to a 2-D case.

### `fluid-openfoam/0/p`

`p` is kinematic pressure. With density set to 1 kg/m³ in the adapter settings,
this is also the pressure divided by density and has dimensions m²/s².

- Initial pressure is 0.
- The outlet pressure is fixed at 0.
- The flap and channel walls use `zeroGradient`.
- Front and back faces are empty.

### `fluid-openfoam/0/phi`

`phi` is the face-flux field: fluid volume flow through each face. It is an
internal OpenFOAM numerical field, not a separate physical input. OpenFOAM
normally calculates and updates it; the initial value is 0.

### `fluid-openfoam/0/pointDisplacement`

This point-vector field stores mesh vertex movement. It starts at `(0 0 0)`.

- Inlet and outlet vertices are fixed.
- The flap vertices receive displacement through the preCICE adapter.
- Upper and lower walls use `slip`, allowing tangential mesh motion.
- Front and back faces are empty.

At runtime, preCICE changes the flap's displacement; OpenFOAM then moves the
surrounding fluid mesh according to `dynamicMeshDict`.

### `fluid-openfoam/constant/transportProperties`

This file defines fluid material behavior:

```text
transportModel Newtonian;
nu = 1 m²/s
```

It declares a Newtonian fluid with kinematic viscosity $\nu_f=1$ m²/s.

### `fluid-openfoam/constant/turbulenceProperties`

```text
simulationType laminar;
```

The reference velocity and flap geometry produce an intentionally laminar
calculation in this case setup. No turbulence model is active.

### `fluid-openfoam/constant/dynamicMeshDict`

This file tells OpenFOAM that the fluid mesh can deform:

```text
dynamicFvMesh dynamicMotionSolverFvMesh;
solver displacementLaplacian;
```

The Laplacian mesh-motion solver distributes vertex displacement. The
diffusivity setting
`quadratic inverseDistance (flap)` makes motion decay strongly with distance
from the flap, keeping the far inlet and outlet portions more stable.

### `fluid-openfoam/system/blockMeshDict`

This file creates the fluid mesh. It defines five hexahedral blocks and sets:

- x direction from -3 to 3;
- y direction from 0 to 4;
- z thickness from 0 to 1;
- no fluid region inside the flap location;
- `x=-0.05` to `x=0.05` and `y=0` to `y=1` as the flap interface zone.

The patch names must match:

- `inlet`;
- `outlet`;
- `flap`;
- `upperWall`;
- `lowerWall`;
- `frontAndBack`.

The `flap` patch is the FSI boundary. `frontAndBack` is empty, while the other
five patches form the physical fluid boundary.

### `fluid-openfoam/system/controlDict`

This controls the run:

- application: `pimpleFoam`;
- start time: 0 s;
- end time: 5 s;
- time-step size: 0.01 s;
- field output every 0.1 s;
- preCICE adapter function-object library loaded.

The adapter function object is:

```text
type preciceAdapterFunctionObject;
errors strict;
```

Strict mode makes adapter setup and data errors stop the fluid solve clearly.

### `fluid-openfoam/system/preciceDict`

This is the OpenFOAM adapter configuration:

- preCICE config: `../precice-config.xml`;
- participant name: `Fluid`;
- module: `FSI`;
- preCICE mesh: `Fluid-Mesh`;
- OpenFOAM patch: `flap`;
- coupling points: face centers;
- read data: `Displacement`;
- write data: `Force`;
- fluid density: 1 kg/m³.

The density is required to convert fluid pressure and traction into force
values appropriate for the structural interface.

### `fluid-openfoam/system/fvSchemes`

This selects the numerical discretization:

- Euler first-order time derivative;
- linear gradient reconstruction;
- bounded upwind for velocity divergence;
- linear corrected Laplacian terms;
- linear interpolation;
- corrected surface-normal gradients.

The upwind choice for `div(phi,U)` is intended to improve stability.

### `fluid-openfoam/system/fvSolution`

This selects the linear solvers and PIMPLE loop controls:

- pressure `p`: PCG with DIC preconditioning;
- pressure tolerance: $10^{-8}$;
- velocity: smooth solver with symmetric Gauss-Seidel;
- four pressure correctors;
- one non-orthogonal corrector;
- consistent PIMPLE mode enabled;
- corrected face fluxes enabled;
- one outer corrector.

### `fluid-openfoam/system/decomposeParDict`

This describes domain decomposition for a parallel OpenFOAM run:

- four subdomains;
- decomposition method `simple`;
- decomposition layout `(2 2 1)`.

It is only needed by the `-parallel` run path.

### `fluid-openfoam/run.sh`

This is the fluid participant run script. It:

1. loads `tools/log.sh`;
2. redirects output to `fluid-openfoam.log`;
3. runs `blockMesh`;
4. calls `tools/run-openfoam.sh`;
5. closes the log with start, finish, and duration lines.

The mesh is regenerated before every run.

## 5. CalculiX solid files

CalculiX combines the mesh and several named node sets into `flap.inp`.

### `solid-calculix/all.msh`

This is the structural mesh. It contains:

- node coordinates;
- element connectivity;
- the node set `Nall`;
- the element set `Eall`.

The flap is 0.1 units thick and 1 unit tall. The mesh has 1470 nodes and
244 elements in the verified case.

### `solid-calculix/fix1_beam.nam`

This file defines `Nfix1`, the nodes along the flap base.

In `flap.inp`, these nodes are fixed in translation directions 1, 2, and 3,
meaning x, y, and z. This makes the base a cantilever support.

### `solid-calculix/interface_beam.nam`

This file defines `Nsurface`, the solid nodes that receive fluid force and send
displacement back to preCICE.

The adapter's `config.yml` uses `patch: surface`, which connects this node set
to the adapter interface named `Solid-Mesh`.

### `solid-calculix/flap.inp`

This is the CalculiX job definition.

It includes the mesh and node sets:

```text
*INCLUDE, INPUT=all.msh
*INCLUDE, INPUT=fix1_beam.nam
*INCLUDE, INPUT=interface_beam.nam
```

The elastic material is:

```text
*ELASTIC
4000000, 0.3
*DENSITY
3000
```

- Young's modulus: 4,000,000 Pa;
- Poisson ratio: 0.3;
- density: 3000 kg/m³.

The dynamic step is:

```text
*STEP, INC=1000000
*DYNAMIC, ALPHA=0.0, DIRECT
1.E-2, 5.0
```

This is a direct dynamic solve with a 0.01 s initial step and a 5 s final time.
The adapter advances it in preCICE time windows.

Boundary conditions:

- `Nfix1, 1, 3` fixes x, y, and z displacement at the base;
- `Nall, 3` fixes z displacement for all nodes, providing a 2-D constraint;
- `CLOAD Nsurface` initializes interface loads to zero. preCICE supplies the
  actual fluid load during the coupled run.

Output requests:

- `*NODE FILE U` writes nodal displacement;
- `*EL FILE S, E` writes element stress and strain.

### `solid-calculix/config.yml`

This is the CalculiX-preCICE adapter configuration:

```yaml
participants:
    Solid:
        interfaces:
        - nodes-mesh: Solid-Mesh
          patch: surface
          read-data: [Force]
          write-data: [Displacement]
precice-config-file: ../precice-config.xml
```

The Solid participant:

- reads `Force`;
- writes `Displacement`;
- uses the `Solid-Mesh` mesh from preCICE;
- maps adapter data to the CalculiX surface patch;
- reads the same XML configuration as the fluid.

The adapter setup and this YAML file must match the XML names exactly.

### `solid-calculix/run.sh`

For a normal coupled run with no arguments:

```bash
ccx_preCICE -i flap -precice-participant Solid
```

`-i flap` uses `flap.inp`; `-precice-participant Solid` identifies the same
participant declared in `precice-config.xml` and `config.yml`.

With `-modal`, the script first calculates a modal-frequency solution and then
starts the coupled problem using `flap_modal.inp`. This special mode is not
required for the standard FSI run.

## 6. Shared scripts and helpers

### `scripts/run-fluid.sh`

Runs the fluid wrapper from the project root. It:

- calculates the project root;
- checks that `blockMesh` and `pimpleFoam` exist;
- enters `fluid-openfoam`;
- regenerates the mesh with `blockMesh`;
- runs `checkMesh`;
- starts `fluid-openfoam/run.sh`.

Start this in one terminal.

### `scripts/run-solid.sh`

Runs the solid participant from the project root. It:

- calculates the project root;
- checks that `ccx` and `ccx_preCICE` exist;
- enters `solid-calculix`;
- starts `ccx_preCICE -i flap -precice-participant Solid`.

Start this in a second terminal.

### `cases/reference_perpendicular_flap/tools/run-openfoam.sh`

This helper starts the selected OpenFOAM application.

- By default, it runs `pimpleFoam` in serial.
- With `-parallel`, it reads `numberOfSubdomains`, runs `decomposePar`,
  starts `mpirun`, and reconstructs the fields with `reconstructPar`.
- It also creates `fluid-openfoam.foam`, which lets ParaView open the case.

### `cases/reference_perpendicular_flap/tools/log.sh`

This helper:

- chooses a log name from the current participant folder;
- records wall-clock start and finish times;
- supplies `close_log`, used by participant run scripts.

It reports waiting time while the participants synchronize as part of the
wall-clock duration.

### `scripts/plot-tip.py`

This script reads the real solid watchpoint log:

```text
solid-calculix/precice-Solid-watchpoint-Flap-Tip.log
```

It:

1. skips comments and invalid lines;
2. uses column 1 as time;
3. uses column 4 as the flap-tip x displacement;
4. writes `flap-tip-displacement.csv`;
5. writes `flap-tip-displacement.png`.

With no arguments, it reads the run's watchpoint from the solid case and writes
the CSV/plot in the project root. Pass a watchpoint path and
`--output-directory` to process archived results without copying them into the
case directory. It stops with an error if no successful watchpoint exists. It
never invents or restores missing FSI results.

### `clean.sh`

This project cleanup script removes generated meshes, time folders, solver
result files, preCICE logs, plots, and Windows download metadata.

- `./clean.sh --dry-run` prints what would be removed.
- `./clean.sh` performs cleanup.
- Source `.msh`, `.nam`, `.inp`, `.xml`, `.yml`, OpenFOAM input folders,
  documentation, scripts, and Git metadata are preserved.

### `git-push.py`

This utility stages all repository changes, creates a commit, and pushes the
current branch to the `origin` remote.

- It asks for a GitHub URL if `origin` is missing.
- It uses the supplied command-line text as the commit message.
- If no message is supplied, it generates a timestamped message.

## 7. How to add or change a setting

Use this short checklist:

| Goal | Main files |
|---|---|
| Change fluid velocity | `0/U` |
| Change inlet or wall behavior | `0/U`, `0/p`, `blockMeshDict` |
| Change fluid viscosity | `constant/transportProperties` |
| Change fluid mesh motion | `constant/dynamicMeshDict`, `0/pointDisplacement` |
| Change solver tolerance or PIMPLE settings | `system/fvSolution` |
| Change numerical schemes | `system/fvSchemes` |
| Change fluid run time or output interval | `system/controlDict` |
| Change force/displacement names or data mapping | `precice-config.xml`, `preciceDict`, `config.yml` |
| Change coupling convergence or time window | `precice-config.xml` |
| Change flap material or density | `solid-calculix/flap.inp` |
| Change fixed or coupled nodes | `fix1_beam.nam`, `interface_beam.nam`, `flap.inp` |
| Change parallel fluid setup | `system/decomposeParDict`, `tools/run-openfoam.sh` |
