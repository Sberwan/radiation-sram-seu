# Integrated Model Verification and Literature Comparison

## Objective

The verification procedure investigates the internal computational consistency and numerical convergence of a reduced-order radiation-to-SRAM simulation framework.

The investigation distinguishes computational verification from quantitative physical validation.

## Direct Electrical Verification

Representative radiation events are constructed using target injected charges below, near, and above the previously extracted critical charge intervals.

The corresponding LET values are calculated from the radiation physics model and passed into the integrated Python–ngspice simulation framework.

Threshold-based predictions are compared against direct transistor-level transient simulations.

Definite predictions are classified as matching, mismatching, or unresolved. Cases within the critical charge interval and cases outside the selected LET range are reported separately.

## Numerical Convergence

Critical charge extraction is repeated using maximum transient timesteps of 2, 1, and 0.5 ps.

The sensitivity of critical charge estimates to binary-search tolerances of 0.10, 0.05, and 0.01 fC is also investigated.

Spatial convergence is evaluated using cell-centered grids of 51 × 51, 101 × 101, 201 × 201, and 401 × 401 points.

The resulting modeled upset areas are compared against the finest tested grid.

## Qualitative Literature Comparison

The framework is compared with established research on radiation-induced charge generation, semiconductor charge collection, SRAM upset mechanisms, SPICE-based transient current modeling, and spatial radiation sensitivity.

The literature establishes the relevance of charge transport, sensitive-region geometry, and circuit restoring feedback to SRAM upset behavior.

## Limitations

Direct electrical verification uses the same underlying circuit and current injection model as the original threshold extraction. Therefore, agreement establishes internal computational consistency rather than independent physical accuracy.

Numerical convergence does not eliminate uncertainty arising from simplified physical assumptions.

The Gaussian overlap model does not explicitly represent cumulative junction charge collection, electric-field-driven drift, recombination, or multi-node charge collection.

The generic circuit parameters are not calibrated to a specific fabricated SRAM technology.

The modeled sensitive upset area must not be interpreted as an experimentally validated upset cross section.

## Results

To be completed using actual generated results:

- Designed verification cases:
- Successfully simulated cases:
- Definite prediction matches:
- Definite prediction mismatches:
- Unresolved cases:
- Definite prediction agreement:
- Timestep convergence results:
- Binary-search convergence results:
- Spatial convergence results:
- Observed anomalies:
- Additional tests required:

## References

Dodd, P. E., and Massengill, L. W. (2003). Basic mechanisms and modeling of single-event upset in digital microelectronics. IEEE Transactions on Nuclear Science, 50(3), 583–602. https://doi.org/10.1109/TNS.2003.813129

Dodd, P. E. (1998). Mechanisms and modeling of single-event upset. Sandia National Laboratories.

Dodd et al. (2001). SEU-sensitive volumes in bulk and SOI SRAMs from first-principles calculations and experiments. IEEE Transactions on Nuclear Science, 48(6), 1893–1903.

Prediction of low-LET ion induced single event upset cross sections for advanced SRAM (2013). Journal of Nuclear Science and Technology. https://doi.org/10.1080/00223131.2013.821959

Single event upset study of 22 nm fully depleted silicon-on-insulator static random access memory with charge sharing effect (2023). Micromachines, 14(8), 1620. https://doi.org/10.3390/mi14081620