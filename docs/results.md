# Results and Interpretation

## Completed run

The coupled run completed at the final preCICE time of 5 s.

The primary processed result is flap-tip displacement. The watchpoint is:

```text
cases/reference_perpendicular_flap/solid-calculix/
precice-Solid-watchpoint-Flap-Tip.log
```

The generated plot and tabulated result are:

- `flap-tip-displacement.png`
- `flap-tip-displacement.csv`

## Flap-tip displacement

The watchpoint file contains 501 numeric samples, including time zero and final
time 5 s.

Key quantities:

| Quantity | Value |
|---|---:|
| Start time | 0 s |
| Final time | 5 s |
| Samples | 501 |
| Initial x-displacement | 0 m |
| Final x-displacement | 0.0473879327 m |
| Maximum absolute x-displacement | 0.198326289 m |

The maximum absolute displacement is reported from all 501 watchpoint samples.
It is not a monotonic assumption and is derived directly from the watchpoint
log.

## Structural output

CalculiX wrote [flap.frd](../cases/reference_perpendicular_flap/solid-calculix/flap.frd).
This FRD file contains the structural result requested by `flap.inp`.

The current minimal scripts process only the preCICE watchpoint. They do not
claim a maximum nodal displacement or von Mises stress that has not been
extracted from `flap.frd`.

## Fluid output

OpenFOAM output time directories extend to 5 s. The final fluid log reported:

- final preCICE time window: 500;
- final time: 5 s;
- close communication channels;
- end of coupled simulation.

The final log confirms that preCICE and the OpenFOAM adapter reached the
configured stopping point. It is not a physical validation result.

## Repeatability

The run has not been repeated and a mesh/time-step convergence study has not
been performed. Therefore:

- no experimental validation is claimed;
- no mesh-independent result is claimed;
- no time-step-independent result is claimed;
- no numerical uncertainty estimate is claimed.
