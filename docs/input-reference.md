# Input-File Reference

## Case tree

```text
cases/reference_perpendicular_flap/
├── precice-config.xml
├── fluid-openfoam/
│   ├── 0/
│   │   ├── U
│   │   ├── p
│   │   └── pointDisplacement
│   ├── constant/
│   │   ├── transportProperties
│   │   ├── dynamicMeshDict
│   │   └── turbulenceProperties
│   └── system/
│       ├── blockMeshDict
│       ├── controlDict
│       ├── decomposeParDict
│       ├── fvSchemes
│       ├── fvSolution
│       └── preciceDict
└── solid-calculix/
    ├── all.msh
    ├── config.yml
    ├── flap.inp
    ├── fix1_beam.nam
    ├── interface_beam.nam
    └── flap.frd
```

## `precice-config.xml`

This XML defines the complete coupling topology.

### Data

```xml
<data:vector name="Force" />
<data:vector name="Displacement" />
```

Both values are three-component vectors.

### Participant meshes

```xml
<mesh name="Fluid-Mesh" dimensions="2"> ... </mesh>
<mesh name="Solid-Mesh" dimensions="2"> ... </mesh>
```

The interface is reduced to 2-D even though the structural mesh is represented
in 3-D internally.

### Fluid participant

```xml
<participant name="Fluid">
  <provide-mesh name="Fluid-Mesh" />
  <receive-mesh name="Solid-Mesh" from="Solid" />
  <write-data name="Force" mesh="Fluid-Mesh" />
  <read-data name="Displacement" mesh="Fluid-Mesh" />
</participant>
```

### Mappings

```xml
<mapping:rbf direction="write"
            from="Fluid-Mesh"
            to="Solid-Mesh"
            constraint="conservative">
```

This maps force from fluid faces to solid nodes conservatively.

```xml
<mapping:rbf direction="read"
            from="Solid-Mesh"
            to="Fluid-Mesh"
            constraint="consistent">
```

This maps displacement from the solid mesh to fluid points consistently.

The basis function and support radius are:

```xml
basis-function:compact-polynomial-c6 support-radius="1."
```

### Solid watchpoint

```xml
<watch-point mesh="Solid-Mesh"
             name="Flap-Tip"
             coordinate="0.0;1" />
```

This samples the data at the undeformed position $(x,y)=(0,1)$.

### Coupling scheme

```xml
<coupling-scheme:parallel-implicit>
  <time-window-size value="0.01" />
  <max-time value="5" />
```

The scheme uses:

- `parallel-implicit`;
- 0.01 s time windows;
- 5 s maximum time;
- 50 maximum sub-iterations;
- relative force residual $5\times10^{-3}$;
- relative displacement residual $5\times10^{-3}$;
- IQN-ILS acceleration.

`m2n:sockets` establishes the participant communication:

```xml
<m2n:sockets acceptor="Fluid" connector="Solid" exchange-directory=".." />
```

## `fluid-openfoam/system/blockMeshDict`

Variables define:

```text
x0=-3, x1=-0.05, x2=0.05, x3=3
y0=0, y1=1, y2=4
z0=0, z1=1
```

The five `hex` blocks create the channel and exclude a solid volume at the
flap location. The `flap` boundary is a wall patch with 33 faces. `frontAndBack`
uses `empty`.

Patch summary:

| Patch | OpenFOAM condition | Function |
|---|---|---|
| `inlet` | fixed velocity | Fluid entry |
| `outlet` | pressure fixed at zero | Fluid exit |
| `flap` | moving wall | FSI interface |
| `upperWall` | no-slip wall | Channel roof |
| `lowerWall` | no-slip wall | Channel floor |
| `frontAndBack` | empty | 2-D reduction |

## `fluid-openfoam/0/U`

The OpenFOAM dimensions vector `[0 1 -1 0 0 0 0]` represents velocity.

```text
internalField uniform (10 0 0);
```

Key boundary types:

- `inlet`: `fixedValue`
- `outlet`: `zeroGradient`
- `flap`: `movingWallVelocity`
- upper/lower walls: `noSlip`
- front/back: `empty`

## `fluid-openfoam/0/p`

The dimensions `[0 2 -2 0 0 0 0]` represent kinematic pressure for a unit
density field. The outlet pressure is fixed at 0.

The flap and wall pressure boundaries use `zeroGradient`.

## `fluid-openfoam/0/pointDisplacement`

This point-vector field carries mesh deformation. It is initialized to zero.
The flap patch receives adapter displacement:

```text
flap
{
    type fixedValue;
    value uniform (0 0 0);
}
```

At runtime, the adapter updates this field.

## `fluid-openfoam/constant/transportProperties`

```text
transportModel Newtonian;
nu nu [0 2 -1 0 0 0 0] 1;
```

The unit value gives kinematic viscosity $\nu_f=1$ m²/s.

## `fluid-openfoam/constant/dynamicMeshDict`

```text
dynamicFvMesh dynamicMotionSolverFvMesh;
motionSolverLibs ("libfvMotionSolvers.so");
solver displacementLaplacian;
displacementLaplacianCoeffs {
    diffusivity quadratic inverseDistance (flap);
}
```

`quadratic inverseDistance (flap)` sets greater mesh deformation near the flap
and more rapidly decaying deformation farther away.

## `fluid-openfoam/system/controlDict`

```text
application pimpleFoam;
startTime 0;
endTime 5;
deltaT 0.01;
writeInterval 0.1;
```

The adapter library and function object are loaded by:

```text
libs ("libpreciceAdapterFunctionObject.so");

functions
{
    preCICE_Adapter
    {
        type preciceAdapterFunctionObject;
        errors strict;
    }
}
```

`errors strict` makes adapter configuration failures produce an error.

## `fluid-openfoam/system/preciceDict`

```text
preciceConfig "../precice-config.xml";
participant Fluid;
modules (FSI);
```

The fluid interface is configured with:

- preCICE mesh: `Fluid-Mesh`;
- OpenFOAM patch: `flap`;
- location: face centers;
- read: `Displacement`;
- write: `Force`;
- fluid density: 1 kg/m³.

## `fluid-openfoam/system/fvSchemes`

This file selects temporal, gradient, divergence, laplacian, interpolation,
and surface-normal-gradient schemes. The important fluid convection choice is:

```text
div(phi,U) bounded Gauss upwind;
```

The first PIMPLE momentum predictor is bounded and conservative.

## `fluid-openfoam/system/fvSolution`

Important entries:

- pressure solver: `PCG/DIC`;
- pressure tolerance: $10^{-8}$;
- pressure relative tolerance: $10^{-3}$;
- final pressure relative tolerance: zero;
- velocity and displacement smoother: symmetric Gauss-Seidel;
- PIMPLE consistent mode: true;
- PIMPLE correctPhi: true;
- four pressure correctors.

## `solid-calculix/flap.inp`

The file includes:

```text
*INCLUDE, INPUT=all.msh
*INCLUDE, INPUT=fix1_beam.nam
*INCLUDE, INPUT=interface_beam.nam
```

Material:

```text
*MATERIAL, Name=EL
*ELASTIC
4000000, 0.3
*DENSITY
3000
```

Here `4000000` is Young's modulus in Pa and `0.3` is Poisson ratio. The density
is 3000 kg/m³.

The direct-dynamic step is:

```text
*STEP, INC=1000000
*DYNAMIC, ALPHA=0.0, DIRECT
1.E-2, 5.0
```

The maximum increment count is 1000000, the initial step size is 0.01 s, and
the step end time is 5 s.

The base is fixed:

```text
*BOUNDARY
Nfix1, 1, 3
```

`1,3` means displacement degrees of freedom 1 through 3 are fixed.

The z-displacement constraint:

```text
*BOUNDARY
Nall, 3
```

fixes out-of-plane displacement for the 2-D reduction.

Output cards:

```text
*NODE FILE
U
*EL FILE
S, E
```

`U` requests displacement, `S` stress, and `E` strain.

## `solid-calculix/config.yml`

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

The `patch: surface` entry names the adapter mesh surface. It corresponds to
the `Nsurface` node set included in `interface_beam.nam`.

## Node sets

`fix1_beam.nam` defines `Nfix1`, containing nodes at the flap base.

`interface_beam.nam` defines `Nsurface`, containing the nodes on the flap
surface that exchange force and displacement with preCICE.
