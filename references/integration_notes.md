# Integrated Radiation-to-SRAM Simulation Framework

## Objective

The integrated framework investigates how radiation energy deposition, spatial charge diffusion, and current pulse duration influence single-event upset conditions in a generic 6T SRAM cell.

## Physical Model

Ion energy deposition is estimated using linear energy transfer, silicon density, and an effective track length.

The deposited energy is converted into generated electron-hole pairs and an equivalent generated charge using the mean electron-hole pair creation energy in silicon.

Charge diffusion is approximated using a two-dimensional Gaussian distribution with a time-dependent spatial spread.

The fraction of the Gaussian charge distribution overlapping a predefined sensitive region is used to estimate effective collected charge.

## Physics-to-Circuit Coupling

The effective collected charge is converted from coulombs to femtocoulombs and used as the total injected charge of a normalized double-exponential current source.

The diffusion time and electrical current decay time constant are treated as independent parameters.

The resulting current transient is applied to the initially high storage node of a generic 6T SRAM cell simulated in ngspice.

## Electrical Classification

The SRAM response is classified as recovery, single-event upset, or unresolved based on the final storage-node voltage trajectories.

The numerical current integral is compared with the effective charge predicted by the radiation model to verify consistency across the coupling interface.

## Verification

Controlled experiments evaluate zero-radiation behavior, LET proportionality, strike-position sensitivity, centered diffusion behavior, and conservation of effective injected charge across different electrical pulse configurations.

## Limitations

The framework is a reduced-order exploratory simulation rather than a calibrated semiconductor radiation transport model.

The Gaussian overlap fraction represents a spatial charge estimate at a selected diffusion time, not cumulative physical junction collection.

The model does not explicitly include carrier drift, recombination, three-dimensional device geometry, or self-consistent electric fields.

The coupling between effective collected charge and injected current is a simplifying modeling assumption.

The generic MOSFET models and exploratory pulse parameters do not establish quantitative predictive accuracy for a fabricated SRAM technology.