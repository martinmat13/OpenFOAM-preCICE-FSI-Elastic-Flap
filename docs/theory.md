# FSI Theory: A Beginner-Friendly Guide to the Perpendicular Flap

This guide explains the physics behind the OpenFOAM–preCICE–CalculiX example
without assuming that the reader already knows multiphysics coupling. Each
equation is followed by what it means, why it is used, and how it relates to
this case.

> **Benchmark, not a ship model.** The channel and material values come from a
> teaching benchmark. They are useful for learning the coupling workflow, but
> they do not represent seawater flowing past a real ship.

## 1. What is happening in this problem?

Imagine a flexible ruler fixed upright to the floor of a channel. Water flows
past it. The flow pushes on the ruler, the ruler bends, and the changed shape
then changes the path of the water.

That feedback loop is **fluid–structure interaction (FSI)**:

1. The fluid applies pressure and shear force to the flap.
2. The flap moves in response to that load.
3. The moving flap changes the fluid boundary.
4. The changed flow creates a new load on the flap.

In this project:

- **OpenFOAM** calculates the moving fluid and its pressure.
- **CalculiX** calculates the flap's deformation and stress.
- **preCICE** passes forces and displacement between the two solvers and
  coordinates their time steps.

Neither solver alone can represent the complete feedback loop. If the flap
were kept fixed, the flow would not respond to its bending. If the fluid force
were applied only once, the fluid would not respond to the flap's motion.

## 2. Important quantities and units

| Quantity | Symbol | Meaning | SI unit |
|---|---|---|---|
| Position | `x` | Where a point is | m |
| Time | `t` | Physical time | s |
| Fluid velocity | `u_f` | Speed and direction of fluid | m/s |
| Pressure | `P` | Normal force per area | Pa = N/m² |
| Density | `rho` | Mass per volume | kg/m³ |
| Dynamic viscosity | `mu` | Resistance to shearing flow | Pa·s |
| Kinematic viscosity | `nu` | Dynamic viscosity divided by density | m²/s |
| Displacement | `d` | Change in position of solid | m |
| Force | `F` | Push or pull | N |
| Stress | `sigma` | Internal force per area in solid | Pa |
| Strain | `epsilon` | Relative deformation | dimensionless |
| Young's modulus | `E` | Material stiffness in extension | Pa |
| Poisson ratio | `nu_s` | Sideways response to stretching | dimensionless |

Symbols with an arrow or multiple components, such as `u` and `F`, are
vectors: they have direction as well as size. Stress has components in more
than one direction.

## 3. Fluid motion: the Navier–Stokes equations

The fluid is modeled as incompressible and Newtonian. In physical-pressure
form, the equations are

![Incompressible Navier–Stokes momentum and continuity equations](equations/fluid-momentum.png)

![Incompressibility condition: divergence of fluid velocity is zero](equations/continuity.png)

The first equation is a momentum balance: **mass times acceleration equals
the forces that make the fluid accelerate**. It is the fluid version of
Newton's second law.

### What each term does

| Term | Plain-language meaning | Flap example |
|---|---|---|
| Physical process | Plain-language meaning | Flap example |
|---|---|---|
| Local acceleration | Flow changes with time at one location | Flow speeds up or slows down as the flap oscillates |
| Convective acceleration | Flow enters a region where velocity differs | Flow speeds up around a narrow gap beside the flap |
| Pressure-gradient force | Pressure pushes from high toward low pressure | Higher pressure on one side of the flap pushes it sideways |
| Viscous momentum diffusion | Viscosity resists velocity differences | Fluid next to a moving flap is dragged by the flap surface |

The continuity equation in the image states that fluid volume does not
accumulate inside an incompressible flow.

For an incompressible fluid, volume is not locally created or destroyed.
For example, if the same amount of water enters a channel section per second
as leaves it, the flow cannot simply pile up in the middle. If the flap
reduces the open passage, the fluid has to adjust its velocity and pressure
around it.

### Pressure used by this OpenFOAM case

The initial `p` field in this case has OpenFOAM dimensions
`[0 2 -2 0 0 0 0]`. This is **kinematic pressure**: physical pressure divided
by density,

![OpenFOAM kinematic pressure equals physical pressure divided by fluid density](equations/kinematic-pressure.png)

Dividing the momentum equation by density gives the form used for an
incompressible solver:

![Incompressible momentum equation using OpenFOAM kinematic pressure](equations/fluid-momentum-kinematic.png)

This distinction matters when interpreting units. Physical pressure `P` is
measured in Pa; OpenFOAM's kinematic `p` here has units m²/s². The pressure
boundary value zero at the outlet is a reference (gauge) value, not a claim
that absolute pressure is zero.

### Fluid properties in the benchmark

- Fluid density is 1 kg/m³.
- Kinematic viscosity is 1 m²/s.
- Inlet speed is 10 m/s.

Dynamic viscosity is density multiplied by kinematic viscosity, so the
reference values give 1 Pa·s.

The Reynolds number compares inertia with viscosity:

![Reynolds number definition](equations/reynolds-number.png)

Using the flap length of 1 m gives a Reynolds number of 10. A small Reynolds number means
viscous effects are important compared with inertia. This is only a scale
estimate for the benchmark, not a substitute for checking the local flow.

### Why `pimpleFoam`?

`pimpleFoam` is an unsteady incompressible OpenFOAM solver. It calculates
velocity and pressure in successive corrections so that both momentum balance
and incompressibility are satisfied. It is appropriate here because the flap
moves in time and the fluid density is treated as constant.

## 4. Solid motion: stress, strain, and elasticity

The flap is fixed at its base and free to bend elsewhere. Fluid loading makes
the solid develop internal stress and displacement.

### Stress and strain

Stress is internal force divided by area. If a small block of material carries
a force of 100 N across an area of 0.01 m², its average stress is 10,000 Pa.

Strain describes the relative change in length. If a 1 m line stretches by
1 mm, its axial strain is

![Axial strain equals change in length divided by original length](equations/axial-strain.png)

Strain has no units because it is a length divided by a length.

### Linear elasticity

For a small, one-dimensional stretch, Hooke's law is

![Hooke's law: stress equals Young's modulus times strain](equations/hookes-law.png)

It says that a stiffer material develops more stress for the same strain.
Equivalently, for the same load, a stiffer material generally deforms less.
For example, with Young's modulus 4,000,000 Pa and a uniaxial stress of
40,000 Pa, this simple formula gives 1% strain. This is an
illustrative calculation, not a measured stress or strain from the simulation.

For a three-dimensional isotropic material, the linear relation is

![Three-dimensional isotropic linear-elastic stress-strain relation](equations/linear-elasticity.png)

where

![Definitions of shear modulus G and Lamé constant lambda](equations/lame-constants.png)

Here:

- G is the shear modulus: resistance to shape change, such as turning a
  square into a parallelogram;
- Lambda is a Lamé elastic constant used in the three-dimensional
  constitutive law;
- The identity tensor leaves a vector unchanged when multiplied by it.
- The trace of the strain tensor is the sum of its three normal strains.

The strain tensor for small deformation is

![Small-strain tensor as the symmetric part of the displacement gradient](equations/small-strain.png)

The displacement gradient measures how displacement changes from one
point to its neighbor. The symmetric part measures stretching and shear,
without counting a pure rigid-body rotation as a strain.

### Young's modulus and Poisson ratio

- Young's modulus is 4,000,000 Pa and sets the flap stiffness.
- Poisson ratio is 0.3 and describes sideways contraction when the material
  is stretched lengthwise.

For example, under a simple uniaxial tensile strain of 0.01, a free material
with Poisson ratio 0.3 has a transverse strain of approximately -0.003. The minus
sign means it gets narrower while getting longer. In a flap, this lateral
response influences how the three-dimensional solid deforms.

### Structural dynamics

A useful whole-structure analogy is a mass attached to a spring:

![Mass, damping, and stiffness balance the applied structural force](equations/structural-dynamics.png)

Here the single-dotted displacement means velocity, and the double-dotted
displacement means acceleration.

| Symbol | Meaning | Everyday analogy |
|---|---|---|
| Mass times acceleration | Inertia force | A heavier object is harder to accelerate |
| Damping times velocity | Damping force | A shock absorber removes motion energy |
| Stiffness times displacement | Elastic restoring force | A spring pulls back when stretched |
| Applied interface force | Fluid load | The flow pushes on the flap |

The distributed continuum form is

![Structural continuum momentum balance](equations/structural-continuum.png)

Here solid density multiplies acceleration, and body force per unit
mass (for example gravity). In words: local structural inertia is balanced
by internal stress forces and body forces.

### How CalculiX turns the flap into a numerical model

The real flap is a continuous piece of material: it has infinitely many
locations, and each location could in principle move. A computer cannot solve
for infinitely many unknowns, so CalculiX divides the flap into small
volumes called **finite elements**. The element corners are **nodes**. The
solution finds the motion at the nodes and uses the element equations to
estimate deformation inside each small volume.

This case uses 1,470 nodes and 244 `C3D8I` elements. `C3D8I` is a
three-dimensional, eight-node brick element with additional internal
deformation modes intended to improve bending behavior. The flap is still
represented by a finite mesh, so a good-looking result does not by itself
prove that the mesh is fine enough.

Each node has three possible translations: x, y, and z. The base node set is
fixed in all three directions. The input also fixes z translation at every
node, so the structural mesh has three-dimensional brick elements but the
allowed motion is constrained to the x-y plane. This is the model's 2-D
structural reduction; it is not a thin shell model.

At each element, CalculiX uses the node motions to calculate local strain,
then uses the elastic material law to calculate stress. It combines all
element contributions into a system of equations for the whole flap. Shared
nodes connect neighboring elements, so force and deformation are transferred
through the mesh rather than computed as unrelated blocks. The fixed base
removes rigid movement of the whole flap, and the fluid load enters at the
interface nodes through the adapter.

### Why the solid calculation is dynamic

The input requests a **direct dynamic** step with a nominal increment of
0.01 s and an end time of 5 s. This means CalculiX solves the flap's
time-dependent motion, not only the final static shape. At each structural
time level, the balance includes:

1. the force from the fluid at the coupled surface;
2. elastic restoring forces from bending and stretching;
3. inertia, because the flap has mass and accelerates as it moves.

The mass contribution comes from the specified density (3,000 kg/m³) and
element volumes. Young's modulus (4,000,000 Pa) and Poisson ratio (0.3)
determine the linear elastic response. There is no separate measured damping
model in this input. The keyword `DIRECT` selects the direct dynamic
procedure rather than a modal-superposition model; `ALPHA=0.0` is the
configured integration parameter. In particular, do not interpret this
setting as proof that the benchmark includes experimentally calibrated
damping.

Within one 0.01 s preCICE window, CalculiX may be called repeatedly with
updated force guesses. Each call computes a structural response for that
window. These repeated calls are **coupling iterations**, not extra physical
time steps. After preCICE accepts the force/displacement exchange, both
participants proceed to the next physical time.

There are two different convergence questions:

- CalculiX's `.cvg` file reports convergence of the structural solve inside
  its increments.
- preCICE's convergence log reports whether force and displacement from the
  fluid and solid participants agree sufficiently between coupling iterations.

A converged structural increment does not automatically mean the coupled FSI
window has converged, and neither convergence test establishes that the
physical answer is accurate.

The benchmark uses:

- Solid density is 3000 kg/m³.
- Young's modulus is 4,000,000 Pa.
- Poisson ratio is 0.3.

Density matters in this transient case because it sets how much force is
needed to accelerate the flap. The provided deck uses a direct-dynamic step.
It does not specify a separate material damping model; do not assume that
real structural damping has been characterized.

## 5. What must match at the fluid-solid surface?

The shared boundary is called the **FSI interface**. At the interface, the
fluid and solid must agree on motion and force.

### Kinematic condition: the wall follows the structure

For a no-slip moving wall,

![No-slip interface condition: fluid velocity equals solid surface velocity](equations/kinematic-interface.png)

The dotted structural displacement is the structural surface velocity. The equality means that
fluid touching the flap moves with the flap instead of sliding through it.
For example, if the flap surface is moving right at 0.2 m/s, the fluid
velocity right at that surface must also be 0.2 m/s in the wall-normal/
tangential components as appropriate.

### Dynamic condition: action and reaction

The traction balance is

![Fluid and solid interface tractions balance](equations/traction-balance.png)

Stress times a surface normal gives force per area (traction). The normals
point outward from their respective domains,
so they point in opposite directions at a shared interface. The equation
therefore says the fluid's push on the solid and the solid's reaction on the
fluid are equal in size and opposite in direction.

In everyday terms, pushing a book across a table pushes the table back by the
same force. The table's motion may be negligible because it is much heavier
or constrained, but the interaction force is still paired.

## 6. How fluid force is calculated

The fluid stress tensor for a Newtonian fluid can be written

![Newtonian fluid stress tensor](equations/fluid-stress.png)

![Fluid rate-of-strain tensor](equations/rate-of-strain.png)

The pressure term pushes normal to the surface. The viscous term represents
shear and viscous normal stresses.

The total force over an interface is

![Total force is the integral of fluid traction over the interface](equations/interface-force.png)

The integral means: add up the force contributions over all small pieces of
the flap surface. A simple analogy is adding the force from every small tile
of pressure on a wall to get the total push on the wall.

The OpenFOAM adapter evaluates the coupling `Force` data at interface face
centers. This is why the fluid interface location is configured as
`faceCenters`.

## 7. Why preCICE transfers data

The fluid and solid meshes are different:

- OpenFOAM has faces on its `flap` patch.
- CalculiX has nodes in its structural surface set.

The interface meshes therefore do not have matching points. preCICE uses
mapping to transfer values between these two different representations.

### Force mapping: conservative

The fluid force is mapped to the solid mesh using a conservative mapping.
“Conservative” here means that the total force should be preserved by the
transfer, within mapping accuracy.

Example: if the fluid applies a total 10 N to a flap, spreading that force
over more structural nodes must not accidentally turn it into 7 N or 13 N.
The force is distributed among the nodes, but the sum should remain consistent.

### Displacement mapping: consistent

The solid displacement is mapped to the fluid mesh using a consistent
mapping. If every solid interface point moves right by 1 mm, the fluid
interface should also receive approximately 1 mm of rightward motion rather
than a different displacement just because its mesh points are arranged
differently.

### Radial-basis-function mapping

The case uses an RBF (radial basis function) mapping. Conceptually, imagine
each known interface value influencing nearby points with a smoothly
decreasing weight. Values from nearby points contribute more than values from
far-away points. The C6 compact polynomial basis goes smoothly to zero beyond
its support radius, set here to 1.0.

The support radius is a mapping parameter, not a physical flap dimension.
Changing it changes which points influence one another and should be treated
as a numerical setting to verify.

## 8. Two-way and one-way coupling

### One-way coupling

One-way coupling transfers information only in one direction. For example,
calculate a fluid force once and apply it to a structure while never sending
the structural motion back to the fluid. This can be useful when the motion
is tiny and has negligible effect on the flow.

### Two-way coupling

Two-way coupling transfers both force and motion. It is needed when the
deforming flap significantly changes the fluid passage or the pressure
distribution. This project is two-way because displacement returns to
OpenFOAM and affects the next fluid calculation.

## 9. Explicit and implicit coupling

The coupled solvers need a rule for how often they exchange information.

### Explicit coupling

An explicit scheme might use the force from the previous time window to
calculate the current structural motion, then continue without repeating the
window. This is cheaper, but the load and motion can lag one another.

Analogy: steering a bicycle while looking only at where it was one second ago.
If the feedback is weak and changes are slow, that may work. If the response is
fast or strong, the delay can cause large errors or instability.

### Implicit coupling

An implicit scheme repeats the same time window:

1. Guess the interface force and displacement.
2. Solve the fluid and solid for that window.
3. Compare the updated interface values with the guesses.
4. Improve the guesses and repeat until they agree closely enough.

This is similar to repeatedly adjusting a balance scale until both sides
match. It costs more solver calls but generally handles stronger feedback
better.

This benchmark uses **parallel implicit coupling**. Both participants advance
within a coupling iteration, and preCICE performs the convergence check.

## 10. Coupling convergence and IQN-ILS

For a coupling window, preCICE compares the interface data from successive
iterations. A relative residual is roughly a measure of how much the value
changed compared with its overall scale:

![Relative coupling residual compares the latest and previous interface values](equations/coupling-residual.png)

Here the interface value can be force or displacement and `current` / `previous` refer to
successive coupling iterations. The configured threshold is `0.005`,
approximately
0.5% relative change according to the preCICE residual definition.

This threshold means “the coupled values stopped changing much between
iterations.” It does **not** mean:

- the physical solution is within 0.5% of reality;
- the mesh is sufficiently fine;
- the time step is sufficiently small;
- the model has been experimentally validated.

The case uses IQN-ILS acceleration. Without acceleration, a simple iteration
could update a guess by a small fixed fraction each time. IQN-ILS uses recent
iteration history to estimate a better next guess, somewhat like using the
recent direction and size of corrections to avoid inching toward the answer.
It helps the coupling iteration converge; it does not change the fluid or
solid physics.

Important settings in this case:

- time-window size: 0.01 s;
- maximum time: 5 s;
- maximum coupling iterations per window: 50;
- force relative convergence limit: 0.005;
- displacement relative convergence limit: 0.005;
- IQN-ILS initial relaxation: 0.5;
- stored/reused time windows: 15.

## 11. Added mass: why coupling can be difficult

When a structure accelerates in a fluid, it must accelerate some surrounding
fluid too. That moving fluid behaves as extra inertia attached to the
structure. This is called **added mass**.

Analogy: it is easier to swing your arm through air than through water. The
water is set in motion with your arm and resists acceleration.

If fluid inertia is strong relative to structural inertia, an explicit
partitioned method may be unstable because each solver reacts to a load based
on an outdated motion. Implicit iterations and acceleration methods help the
two solvers reach a mutually compatible force and displacement.

The benchmark uses a much denser solid than fluid (3000 versus 1 kg/m³), but
the effective added-mass behavior also depends on geometry, motion direction,
and how much fluid moves with the flap. Density comparison alone is not a
complete stability analysis.

## 12. How the fluid mesh moves

OpenFOAM must deform its computational mesh when the flap moves. The mesh
motion field is not a physical material; it is a way of moving the numerical
cells so that they continue to fit around the moving boundary.

The case uses a Laplacian mesh-motion equation, conceptually similar to
stretching a net:

![Laplacian mesh-motion equation](equations/mesh-motion.png)

Here mesh displacement is the change in fluid-grid point positions, and the
diffusivity controls how motion
spreads through the mesh. The flap boundary motion is imposed, and the
surrounding mesh deforms smoothly to accommodate it.

The configured inverse-distance diffusivity makes the mesh more resistant to
deformation far from the flap and allows more deformation close to the moving
patch. The mesh can still become poor if the flap moves too far for the mesh
resolution; mesh quality needs to be monitored.

The mesh-motion equation is not the structural elasticity equation. CalculiX
solves the flap's physical deformation; OpenFOAM's mesh-motion solver only
moves fluid cells.

## 13. Time step and time window

The configured step is 0.01 s. The simulation runs to 5 s, which
gives 500 nominal time advances:

![Number of time advances for a five-second run with 0.01-second steps](equations/time-steps.png)

The **time step** is the interval a solver advances. The **coupling time
window** is the interval over which participants exchange data and iterate.
This tutorial uses the same value, 0.01 s, for both.

OpenFOAM writes fields every 0.1 s, so not every internal time step is saved
as a complete fluid field. preCICE's flap-tip watchpoint records 501 values
from time zero through time 5 s, including the initial value.

A smaller time step can better resolve fast motion but costs more. A larger
time step is cheaper but can miss rapid changes or destabilize the coupling.
The present run has not been compared against a time-step-refined run, so
time-step independence is not established.

## 14. What the benchmark assumes

The supplied case makes simplifications so the coupling can be learned:

- two-dimensional fluid flow represented by a one-cell-thick 3-D mesh;
- incompressible Newtonian fluid;
- constant density and viscosity;
- simple channel and flap geometry;
- homogeneous isotropic linear elastic material;
- geometrically linear structural mechanics;
- fixed flap base;
- no measured experimental reference;
- no separately characterized damping;
- no real free surface, waves, cavitation, or ship-scale geometry.

These are benchmark assumptions, not universal facts about fluids or
structures.

## 15. What the simulation result does and does not mean

The coupled run reached 5 s and generated a flap-tip watchpoint and CalculiX
result file. The measured maximum absolute x-displacement from the watchpoint
was about 0.1983 m for this run.

That number answers: “What did this particular numerical model calculate
with these input files and numerical settings?”

It does not by itself answer:

- “What would a real flap or ship do?”
- “Is the answer independent of mesh and time step?”
- “Is the answer experimentally accurate?”

To establish numerical confidence, compare finer meshes, smaller time steps,
coupling residuals, force balance, and repeat runs. To establish physical
validation, compare against independent measurements for a matching
experiment.

## 16. Connection to marine structures

The same feedback pattern appears in marine hydroelasticity:

- waves and flow load a flexible ship hull;
- hull deformation changes the flow and pressure;
- repeated wave loading can cause springing (vibration near a natural
  frequency);
- slamming can cause short impulsive loads and whipping (transient hull
  vibration).

The perpendicular flap teaches the data exchange and solver coupling needed
for those problems. It does not include free-surface waves, slamming,
cavitation, ship-scale turbulence, realistic hull structure, or experimental
calibration. Treat it as a learning example, not a ship-design prediction.

## 17. Suggested reading order

1. Read sections 1–2 for the physical picture and vocabulary.
2. Read sections 3–4 to see what each solver computes.
3. Read sections 5–7 to understand what is exchanged at the interface.
4. Read sections 8–12 to understand coupling iterations and moving meshes.
5. Read sections 13–16 to interpret the result and its limitations.
6. Use [methodology.md](methodology.md) for the actual numerical workflow and
   [input-reference.md](input-reference.md) to connect theory to each file.
