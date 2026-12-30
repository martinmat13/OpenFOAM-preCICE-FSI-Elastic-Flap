# Perpendicular-Flap Fluid-Structure Coupling

A minimal two-way FSI example using OpenFOAM `pimpleFoam`, preCICE, and
CalculiX. This is the official perpendicular-flap tutorial case, kept only in
the two participant directories needed for a coupled run.

## Case layout

```text
cases/reference_perpendicular_flap/
  precice-config.xml
  fluid-openfoam/
  solid-calculix/
  tools/
scripts/
```

The channel is 6 units long and 4 units high. The flap is 1 unit tall and
0.1 units thick. The reference fluid velocity is 10 m/s.

## Requirements

- OpenFOAM v2512
- preCICE v3
- OpenFOAM preCICE adapter
- CalculiX `ccx`
- CalculiX preCICE adapter `ccx_preCICE`
- Open MPI
- Python 3 with Matplotlib and NumPy

Verified installation:

- OpenFOAM v2512
- preCICE 3.5.0
- OpenFOAM adapter v1.4.0
- CalculiX-preCICE 2.20.2

## Actual result

The coupled run completed at 5 s. The preCICE watchpoint contains 501 samples.
The maximum absolute flap-tip x-displacement was 0.198326289 m.

The generated outputs are:

- `flap-tip-displacement.png`
- `flap-tip-displacement.csv`
- `cases/reference_perpendicular_flap/solid-calculix/flap.frd`
- `cases/reference_perpendicular_flap/fluid-openfoam/`

## Documentation

- [Theory](docs/theory.md)
- [Methodology](docs/methodology.md)
- [Implementation and input reference](docs/input-reference.md)
- [Results and interpretation](docs/results.md)

For a complete startup and runtime flowchart, read the [coupling and time-step
evolution sections](docs/methodology.md#1-participant-partition). They explain
participant startup, socket communication, mesh mapping, implicit
sub-iterations, IQN-ILS acceleration, time-window advancement, and output
generation.

## Run

Open two terminals in this directory.

Terminal 1:

```bash
./scripts/run-fluid.sh
```

Terminal 2:

```bash
./scripts/run-solid.sh
```

Wait for both participants to finish or stop with a clear solver error.
Do not report a result until the participants create and complete the run.

## Plot the flap-tip displacement

After a successful run:

```bash
./scripts/plot-tip.py
```

This reads only the actual preCICE watchpoint log:

```text
cases/reference_perpendicular_flap/solid-calculix/
precice-Solid-watchpoint-Flap-Tip.log
```

## Clean generated files

From the project root, preview cleanup first:

```bash
./clean.sh --dry-run
```

Then remove generated OpenFOAM time directories and mesh cache, CalculiX and
preCICE outputs, the root plot/CSV, and any `Zone.Identifier` sidecars:

```bash
./clean.sh
```

The script preserves the input case, initial conditions, documentation, scripts,
and Git metadata. It does not remove the root directory or case source files.
