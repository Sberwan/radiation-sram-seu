# 6T SRAM Electrical Model

## Architecture

A conventional 6T SRAM cell consists of two cross-coupled CMOS inverters and two NMOS access transistors. The cross-coupled inverters provide regenerative feedback, allowing the cell to maintain either of two stable logical states.

## Operating Mode

This research focuses on hold-mode operation, with the word line disabled and the access transistors turned off.

## Radiation-Induced Upsets

Radiation-induced charge collection can generate a transient current at a sensitive storage node. Depending on the magnitude and temporal characteristics of this current, the cell may recover its original state or transition into its opposite stable state.

## Critical Charge

Critical charge is defined as the minimum injected charge required to induce an upset under specified circuit and current pulse conditions.

Critical charge depends on transistor characteristics, node capacitance, supply voltage, restoring currents, and the temporal characteristics of the injected current.

## Modeling Scope

A generic 6T CMOS SRAM cell will be implemented using ngspice. Radiation-induced charge collection will be represented using a double-exponential transient current source.

The model is intended to investigate relative physical and electrical relationships rather than predict the absolute radiation sensitivity of a specific fabricated semiconductor technology.

## Baseline 6T SRAM Implementation

A conventional six-transistor SRAM cell was implemented in ngspice using generic Level 1 NMOS and PMOS transistor models.

The circuit consists of two cross-coupled CMOS inverters and two NMOS access transistors. A supply voltage of 1 V and a constant low word-line voltage establish hold-mode operation.

The transistor channel length is 0.18 µm. Pull-up, pull-down, and access transistor widths are 0.4 µm, 0.8 µm, and 0.4 µm, respectively. An additional lumped capacitance of 2 fF is assigned to each storage node.

Transient analysis is performed over 5 ns with a maximum simulation time step of 1 ps. Storage-node voltage waveforms are exported from ngspice and processed using Python.

Baseline verification is designed to evaluate both stable memory states and recovery from small initial voltage disturbances before introducing radiation-induced current injection.

The selected transistor parameters are exploratory and are not calibrated to a specific fabrication technology. Consequently, subsequent critical-charge results should be interpreted within the assumptions of this simplified circuit model.


## Radiation-Induced Current Injection

Radiation-induced charge collection is represented by a behavioral double-exponential current source connected between the initially high SRAM storage node and ground.

The current pulse is parameterized by total injected charge, a rise-related time constant, a decay time constant, and a strike time.

The pulse is normalized so that its analytical time integral equals the specified injected charge. Numerical integration of the simulated current waveform is used to verify charge normalization.

Initial experiments use rise and decay time constants of 10 ps and 100 ps, respectively, with the radiation event occurring at 1 ns.

The injected charge is varied while transistor dimensions, supply voltage, storage-node capacitances, and pulse time constants remain fixed.

An upset is identified when both storage nodes transition into their opposite logical states and remain there after the current transient. Recovery and unresolved states are classified separately.

This implementation represents the electrical effects of radiation-induced charge collection rather than directly simulating ion transport within a semiconductor device. The selected current pulse parameters are exploratory and are not calibrated to experimental radiation data.

## Automated Critical Charge Extraction

A Python-based simulation framework was implemented to automate transient SRAM simulations in ngspice. The framework generates temporary netlists with configurable injected charge and double-exponential pulse parameters.

Python communicates with ngspice through subprocess execution. Each simulation is performed in an isolated temporary directory to prevent interference from previously generated simulation outputs.

The numerical current waveform is integrated to verify the specified injected charge. SRAM outcomes are classified as recovery, single-event upset, or unresolved based on the storage-node voltages during the final 0.5 ns of the simulation.

An initial coarse charge sweep establishes a search interval between the highest sampled recovery charge and the lowest sampled upset charge. Sampled monotonicity is checked before applying binary search.

Binary search progressively reduces the threshold interval until its width satisfies a specified numerical tolerance, initially set to 0.1 fC.

The critical charge is estimated as the midpoint of the final interval. Both interval boundaries, the numerical search resolution, and the associated voltage and current waveforms are preserved for subsequent analysis.

The extracted critical charge is conditional on the selected transistor model, circuit parameters, initial memory state, operating mode, and radiation-induced current pulse shape. It does not represent an experimentally calibrated critical charge for a specific semiconductor technology.

## Influence of Current Pulse Duration on SRAM Critical Charge

A parametric investigation was conducted to evaluate the influence of the radiation-induced current transient's decay time constant on the critical charge of a generic 6T SRAM cell.

The double-exponential current source was configured with a fixed rise-related time constant of 10 ps and six decay time constants: 25, 50, 100, 200, 300, and 500 ps.

For each pulse configuration, an automated coarse charge sweep and binary search were performed to estimate the critical charge within a numerical search interval of 0.1 fC or less.

The supply voltage, transistor models, transistor dimensions, storage-node capacitances, initial memory state, and struck node were held constant.

The extracted critical charge, analytical peak current at the estimated threshold, search intervals, and near-threshold voltage and current waveforms were preserved for comparative analysis.

The experiment investigates the competition between radiation-induced transient current and the SRAM's regenerative restoring mechanism.

The decay time constant is treated as an independent electrical pulse-shape parameter rather than a direct measurement of microscopic carrier collection time. The results are conditional on the simplified circuit and current injection models and are not calibrated to a specific semiconductor technology.