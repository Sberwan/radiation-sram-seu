# Radiation-Induced Single-Event Upsets in 6T SRAM

A GPT-guided computational investigation connecting radiation physics and transistor-level circuit simulation using Python and ngspice.

## Overview

Energetic particles encountered in space can deposit energy in semiconductor materials, generate electrical charge, and disturb the state of digital memory cells.

This project investigates the physical and electrical conditions under which radiation-induced current transients can cause single-event upsets (SEUs) in a conventional six-transistor SRAM cell.

## Research Question

How do ion energy deposition, charge diffusion, and collection-current duration influence the conditions for single-event upsets in 6T SRAM cells?

## Objectives

- Model ion energy deposition in silicon.
- Estimate radiation-generated charge.
- Investigate spatial charge diffusion and sensitive-region overlap.
- Implement a transistor-level 6T SRAM model.
- Simulate radiation-induced double-exponential current pulses.
- Automate critical charge extraction using binary search.
- Investigate the influence of current pulse duration.
- Integrate radiation physics and electrical circuit simulations.
- Generate multidimensional SEU condition maps.
- Investigate computational consistency and numerical convergence.

## Computational Framework

The framework connects two computational domains:

**Radiation physics — Python**

- LET-based energy deposition
- Electron-hole pair generation
- Two-dimensional Gaussian diffusion
- Effective sensitive-region charge estimation

**Electrical simulation — ngspice**

- Six-transistor CMOS SRAM
- Hold-mode operation
- Double-exponential current injection
- Transient electrical response
- Critical charge extraction

The effective charge estimated by the radiation model is used to parameterize the electrical current transient injected into the SRAM storage node.

## Methodology

The investigation was organized into three stages:

### Stage 1 — Radiation Physics

Implementation and verification of energy deposition, charge generation, Gaussian diffusion, and effective charge estimation.

### Stage 2 — Transistor-Level SRAM Simulation

Construction of a generic 6T SRAM cell, verification of its stable memory states, radiation-induced current injection, automated critical charge extraction, and current pulse duration sweeps.

### Stage 3 — Integrated Investigation

Coupling of the physical and electrical models, multidimensional parameter sweeps, SEU condition maps, critical LET boundaries, direct ngspice cross-checks, and numerical convergence analysis.

## Repository Structure

- `radiation/` — Radiation physics models
- `circuit/` — SRAM circuit models and simulation tools
- `integration/` — Physics-to-circuit coupling
- `experiments/` — Computational experiments and verification
- `references/` — Scientific notes and literature
- `results/data/` — Numerical results
- `results/figures/` — Scientific visualizations

## Installation

Requirements:

- Python
- ngspice
- NumPy
- SciPy
- Matplotlib
- Pandas

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Install ngspice separately and ensure that its command-line executable is available through the system PATH.

Run the environment verification:

```bash
python test_setup.py
```

Execute experiment modules from the repository root.

## Verification

The framework includes mathematical verification, independent component checks, direct electrical cross-checks, and numerical convergence investigations.

These procedures evaluate internal computational consistency and sensitivity to numerical resolution.

They do not constitute independent experimental validation.

## Model Limitations

- Generic, uncalibrated MOSFET models.
- Simplified two-dimensional Gaussian charge diffusion.
- Predefined sensitive-region geometry.
- Effective charge estimation rather than explicit cumulative junction charge collection.
- Single-node current injection.
- No explicit electric-field-driven drift, recombination, or multi-node charge sharing.
- No TCAD or experimental irradiation validation.

The framework is intended for educational and exploratory computational investigations. It should not be used to predict actual spacecraft memory failure rates or experimentally validated SEU cross sections.

## Learning Methodology and AI Assistance

This project was developed by following a GPT-generated interactive technical tutorial designed around the research question.

GPT assisted with theoretical explanations, implementation, debugging, experimental design, and documentation.

The project involved executing simulations, modifying parameters, examining results, investigating computational behavior, and reviewing the limitations of the implemented models.

This repository documents a guided learning and computational implementation exercise based on established radiation-effects and semiconductor modeling concepts. It does not claim an independently invented scientific modeling methodology.

## References

Scientific references and supporting research notes are available in the `references/` directory.

## Future Work

- Technology-specific transistor models
- More realistic charge transport and collection models
- Multi-node charge injection
- TCAD-based investigations
- Comparison with experimental irradiation data

## Author

Sofia Berwanger

Exploring space technology, semiconductor physics, and radiation-tolerant electronics.