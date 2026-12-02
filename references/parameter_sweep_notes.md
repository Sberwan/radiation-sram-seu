# SEU Condition Maps and Parameter-Space Investigation

## Objective

The parameter-space investigation evaluates the combined influence of ion energy deposition, strike position, effective diffusion time, and current pulse duration on predicted single-event upset conditions in a generic 6T SRAM cell.

## Computational Approach

The reduced-order radiation physics model estimates effective sensitive-region charge for each combination of physical parameters.

Critical charge intervals previously extracted through automated ngspice simulations and binary search are used as electrical upset thresholds.

This approach enables efficient evaluation of large parameter spaces without requiring an independent transistor-level simulation for every physical parameter combination.

## Classification

Each parameter combination is classified as predicted recovery, threshold interval, or predicted single-event upset according to the relationship between effective injected charge and the corresponding lower and upper critical charge bounds.

The classification assumes monotonic upset behavior over the relevant injected-charge range.

## Parameter Sweeps

Four condition maps are generated:

- LET versus strike position.
- LET versus effective diffusion time.
- LET versus current decay time constant.
- Two-dimensional spatial strike position.

Critical LET boundaries are additionally derived from the proportional relationship between LET and effective injected charge.

Only directly simulated current decay constants are used in the pulse-duration investigation. No interpolation or extrapolation of critical charge is performed.

## Numerical Resolution

The continuous two-dimensional parameter sweeps use 201 samples per axis. The pulse-duration map uses six independently simulated decay constants and 201 LET values.

The binary-search threshold intervals are preserved in the classification and propagated into the critical LET boundaries.

## Limitations

The generated maps represent deterministic predictions within a simplified radiation-to-circuit coupling framework.

They do not represent measured upset probabilities, experimentally calibrated threshold LET values, device cross sections, or the actual sensitive geometry of a fabricated SRAM cell.

The results depend on the assumed sensitive-region geometry, effective diffusion parameters, generic MOSFET models, and double-exponential current pulse representation.

Selected predictions will be independently checked through direct ngspice simulations during integrated model verification.