# Theory of the Perpendicular-Flap FSI Problem

## 1. Physical problem

A viscous incompressible fluid enters a rectangular channel from the left at
10 m/s. An elastic cantilever flap rises from the bottom wall near the channel
center. The fluid pressure and viscous traction deform the flap. The structural
deformation changes the fluid boundary and therefore changes the subsequent
fluid loading.

This is a two-way, partitioned FSI problem:

1. OpenFOAM calculates fluid velocity and pressure.
2. The OpenFOAM adapter writes interface force to preCICE.
3. preCICE maps force onto the CalculiX interface.
4. CalculiX calculates structural displacement.
5. preCICE maps displacement onto the fluid interface.
6. OpenFOAM moves its mesh and advances the fluid solution.

## 2. Incompressible fluid equations

For the fluid domain $\Omega_f(t)$, the incompressible Navier-Stokes equations
are

$$
\rho_f\left(
\frac{\partial \mathbf{u}_f}{\partial t}
+\mathbf{u}_f\cdot\nabla\mathbf{u}_f
\right)
=-\nabla p+\mu_f\nabla^2\mathbf{u}_f,
$$

$$
\nabla\cdot\mathbf{u}_f=0.
$$

Here:

| Symbol | Definition | Units |
|---|---|---|
| $\mathbf{u}_f$ | Fluid velocity | m/s |
| $p$ | Kinematic or gauge pressure as solved by OpenFOAM | m²/s² |
| $\rho_f$ | Fluid density | kg/m³ |
| $\mu_f$ | Dynamic viscosity | Pa·s |
| $\nu_f=\mu_f/\rho_f$ | Kinematic viscosity | m²/s |

The reference value is $\nu_f=1$ m²/s and $\rho_f=1$ kg/m³. The physical
Reynolds number based on a unit flap length is approximately
$Re=\rho_f U L/\mu_f=UL/\nu_f=10$. This is only a scaling estimate for the
idealized benchmark.

OpenFOAM solves the incompressible equations with `pimpleFoam`, an unsteady
PIMPLE pressure-velocity solver. `PIMPLE` combines outer PISO corrections and
implicit SIMPLE-type pressure correction.

## 3. Structural equations

The CalculiX direct-dynamic problem uses linear structural dynamics:

$$
\mathbf{M}_s\ddot{\mathbf{d}}
+\mathbf{C}_s\dot{\mathbf{d}}
+\mathbf{K}_s\mathbf{d}
=\mathbf{f}_{\Gamma}.
$$

For the material continuum,

$$
\rho_s\ddot{\mathbf{d}}-\nabla\cdot\boldsymbol{\sigma}
=\rho_s\mathbf{b}_s.
$$

For isotropic linear elasticity,

$$
\boldsymbol{\sigma}
=\lambda\,\mathrm{tr}(\boldsymbol{\epsilon})\mathbf{I}
+2G\boldsymbol{\epsilon},
$$

$$
\boldsymbol{\epsilon}
=\frac12\left(\nabla\mathbf{d}
+(\nabla\mathbf{d})^T\right),
$$

with

$$
G=\frac{E}{2(1+\nu_s)},\qquad
\lambda=\frac{E\nu_s}{(1+\nu_s)(1-2\nu_s)}.
$$

The benchmark uses $E=4\times10^6$ Pa, $\nu_s=0.3$, and
$\rho_s=3000$ kg/m³.

| Symbol | Meaning |
|---|---|
| $\mathbf{d}$ | Structural displacement |
| $\boldsymbol{\epsilon}$ | Infinitesimal strain |
| $\boldsymbol{\sigma}$ | Cauchy stress |
| $E$ | Young's modulus |
| $\nu_s$ | Poisson ratio |
| $\rho_s$ | Structural density |
| $\mathbf{M}_s,\mathbf{C}_s,\mathbf{K}_s$ | Mass, damping and stiffness matrices |

The model is geometrically linear. The flap geometry, material, and boundary
conditions must remain in a range where linearized structural behavior is
adequate.

## 4. Coupling conditions

On the common interface $\Gamma$:

**Kinematic condition**

$$
\mathbf{u}_f=\dot{\mathbf{d}}_s.
$$

**Dynamic condition**

$$
\boldsymbol{\sigma}_f\mathbf{n}_f
+\boldsymbol{\sigma}_s\mathbf{n}_s=0.
$$

The first condition requires fluid velocity to follow the moving boundary.
The second transfers equal and opposite traction. In the numerical benchmark,
OpenFOAM writes force and reads displacement while CalculiX does the inverse.

## 5. Data transfer

The hydrodynamic force is the integral of surface traction:

$$
\mathbf{F}_{f\rightarrow s}
=\int_{\Gamma}\boldsymbol{\sigma}_f\mathbf{n}_f\,dA.
$$

For force, the fluid-to-solid mapping is conservative. This is appropriate
because nodal loads must retain the total transferred force. For displacement,
the solid-to-fluid mapping is consistent, which preserves the displacement
field locally.

The mesh mapping uses radial basis functions with the compact polynomial C6
basis function and support radius 1.0.

## 6. Implicit partitioned coupling

One time window is sub-iterated until the relative displacement and force
residuals fall below $5\times10^{-3}$ or the iteration limit is reached.

The coupling scheme is:

- parallel implicit;
- time window $0.01$ s;
- maximum 50 iterations;
- IQN-ILS acceleration;
- initial relaxation $0.5$;
- maximum 100 reused iterations;
- 15 time windows reused;
- QR2 filter limit $1\times10^{-2}$.

IQN-ILS accelerates convergence of the partitioned force/displacement fixed-point
iteration. It does not alter the continuum equations.

## 7. Mesh motion

OpenFOAM uses `displacementLaplacian` with quadratic inverse-distance
diffusivity based on the `flap` patch. It propagates flap displacement through
the fluid mesh. This is a mesh-motion model, not a second structural solve.
