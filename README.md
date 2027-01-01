# Perpendicular-Flap Fluid-Structure Coupling

A minimal two-way FSI example using OpenFOAM `pimpleFoam`, preCICE, and
CalculiX. This case is derived from the official preCICE perpendicular-flap tutorial,
adapted to the OpenFOAM and CalculiX participants.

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

## Requirements and environment setup

- OpenFOAM v2512
- preCICE v3
- OpenFOAM preCICE adapter built for the selected OpenFOAM installation
- CalculiX `ccx`
- CalculiX preCICE adapter `ccx_preCICE`
- Python 3.9+ with the packages in `requirements.txt`
- Open MPI (only needed for the optional parallel OpenFOAM run)

Verified installation:

- OpenFOAM v2512
- preCICE 3.5.0
- OpenFOAM adapter v1.4.0
- CalculiX-preCICE 2.20.2

Install preCICE and both adapters using their version-matched installation
instructions: [preCICE installation](https://precice.org/installation-overview.html),
[OpenFOAM adapter](https://precice.org/adapter-openfoam-overview.html), and
[CalculiX adapter](https://precice.org/adapter-calculix-overview.html). The
OpenFOAM adapter library must be available to the selected OpenFOAM environment.

In each terminal, load the OpenFOAM environment (use the path for your
installation; this is the OpenFOAM v2512 package path on Debian/Ubuntu):

```bash
source /usr/lib/openfoam/openfoam2512/etc/bashrc
echo "$WM_PROJECT_VERSION"
command -v blockMesh
command -v pimpleFoam
command -v ccx
command -v ccx_preCICE
```

The `echo` command should report v2512, and each `command -v` should print a
path. The participant scripts also check for their executables; adapter
loading/configuration errors are reported when a participant starts.

Install the plotting packages in an isolated Python environment from the
project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

## Automated checks

The lightweight checks do not launch either solver. They verify required input
files, the preCICE configuration structure, CalculiX include paths, and shell
syntax. Run them locally with:

```bash
python3 scripts/validate-case.py
python3 -m py_compile scripts/plot-tip.py scripts/validate-case.py
bash -n clean.sh scripts/run-fluid.sh scripts/run-solid.sh \
  cases/reference_perpendicular_flap/fluid-openfoam/run.sh \
  cases/reference_perpendicular_flap/solid-calculix/run.sh \
  cases/reference_perpendicular_flap/tools/log.sh \
  cases/reference_perpendicular_flap/tools/run-openfoam.sh
```

GitHub Actions runs these checks on pushes and pull requests. They do not
replace a coupled solver run.

## Provenance and license

This case is derived from the
[official preCICE perpendicular-flap tutorial](https://precice.org/tutorials/perpendicular-flap/)
and its [OpenFOAM/CalculiX input files](https://github.com/precice/tutorials/tree/develop/perpendicular-flap).
The upstream tutorial repository's license is included in [LICENSE](LICENSE).
Solver software, preCICE, and the adapters remain separately licensed by their
respective projects.

## Actual result

The reference run completed at 5 s. The raw watchpoint log, derived CSV, and
plot are archived in [docs/results/reference-run](docs/results/reference-run/),
so the reported displacement values can be checked without generated solver
directories. See [the result notes](docs/results.md) for details.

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

To regenerate the archived plot and CSV from the checked-in raw watchpoint:

```bash
./scripts/plot-tip.py \
  docs/results/reference-run/precice-Solid-watchpoint-Flap-Tip.log \
  --output-directory docs/results/reference-run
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
