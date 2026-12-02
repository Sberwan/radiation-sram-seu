
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from experiments.seu_condition_maps import (
    load_qcrit_data,
    get_threshold
)

from radiation.energy_deposition import generated_charge

from radiation.charge_diffusion import (
    collection_fraction
)


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "results" / "data"
FIGURE_DIR = ROOT / "results" / "figures"

NETLIST = ROOT / "circuit" / "sram_seu.cir"

NGSPICE = "ngspice_con"

RISE_PS = 10
DECAY_PS = 100


def replace_line(text, pattern, replacement):

    updated, count = re.subn(
        pattern,
        replacement,
        text,
        flags=re.IGNORECASE | re.MULTILINE
    )

    if count != 1:

        raise RuntimeError(
            f"Expected one matching netlist line: "
            f"{pattern}; found {count}"
        )

    return updated


def simulate_convergence(
    charge_fc,
    timestep_ps,
    decay_ps=DECAY_PS,
    stop_ns=None
):

    netlist = NETLIST.read_text(
        encoding="utf-8"
    )

    # Extend duration beyond the current pulse.
    if stop_ns is None:

        stop_ns = max(
            5.0,
            1.0 + 20 * decay_ps / 1000 + 2.0
        )

    netlist = replace_line(
        netlist,
        r"^[ \t]*\.param[ \t]+QINJ[ \t]*=.*$",
        f".param QINJ={charge_fc:.12g}f"
    )

    netlist = replace_line(
        netlist,
        r"^[ \t]*\.param[ \t]+TR[ \t]*=.*$",
        f".param TR={RISE_PS}p"
    )

    netlist = replace_line(
        netlist,
        r"^[ \t]*\.param[ \t]+TF[ \t]*=.*$",
        f".param TF={decay_ps}p"
    )

    netlist = replace_line(
        netlist,
        r"^[ \t]*\.tran[ \t]+.*$",
        f".tran {timestep_ps}p "
        f"{stop_ns}n 0 {timestep_ps}p UIC"
    )

    netlist = replace_line(
        netlist,
        r"^[ \t]*wrdata[ \t]+.*$",
        "wrdata waveform.dat v(q) v(qb) i(VSENSE)"
    )

    with tempfile.TemporaryDirectory() as directory:

        workdir = Path(directory)

        circuit_file = workdir / "temporary.cir"

        circuit_file.write_text(
            netlist,
            encoding="utf-8"
        )

        process = subprocess.run(
            [
                NGSPICE,
                "-b",
                "temporary.cir"
            ],
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=60
        )

        output_file = workdir / "waveform.dat"

        if (
            process.returncode != 0
            or not output_file.exists()
        ):

            raise RuntimeError(
                process.stdout
                + "\n"
                + process.stderr
            )

        data = np.loadtxt(
            output_file,
            skiprows=1
        )

    if (
        data.ndim != 2
        or data.shape[1] != 4
        or not np.isfinite(data).all()
    ):

        raise RuntimeError(
            "Invalid waveform data"
        )

    time = data[:, 0]
    q = data[:, 1]
    qb = data[:, 2]
    current = data[:, 3]

    if np.any(np.diff(time) <= 0):
        raise RuntimeError("Invalid time axis")

    if time[-1] < stop_ns * 1e-9 * 0.999:
        raise RuntimeError("Incomplete simulation")

    # Inspect the entire final 0.5 ns.
    final = time >= time[-1] - 0.5e-9

    if (
        np.all(q[final] > 0.8)
        and np.all(qb[final] < 0.2)
    ):

        outcome = "Recovery"

    elif (
        np.all(q[final] < 0.2)
        and np.all(qb[final] > 0.8)
    ):

        outcome = "SEU"

    else:

        outcome = "Unresolved"

    measured_charge_fc = (
        np.trapezoid(current, time) * 1e15
    )

    if not np.isclose(
        measured_charge_fc,
        charge_fc,
        rtol=0.01,
        atol=0.001
    ):

        raise RuntimeError(
            "Current integral mismatch"
        )

    return {
        "outcome": outcome,
        "measured_charge_fc": measured_charge_fc,
        "actual_max_step_ps":
            np.max(np.diff(time)) * 1e12
    }


def resolve_outcome(
    charge,
    timestep,
    decay_ps
):

    result = simulate_convergence(
        charge,
        timestep,
        decay_ps
    )

    if result["outcome"] == "Unresolved":

        longer_stop = 2 * max(
            5.0,
            1.0 + 20 * decay_ps / 1000 + 2
        )

        result = simulate_convergence(
            charge,
            timestep,
            decay_ps,
            stop_ns=longer_stop
        )

    if result["outcome"] == "Unresolved":

        raise RuntimeError(
            f"Unresolved outcome at {charge:.6f} fC"
        )

    return result["outcome"]


def extract_qcrit(
    timestep,
    tolerance,
    initial_upper,
    decay_ps=DECAY_PS
):

    lower = 0.0
    upper = initial_upper

    if resolve_outcome(
        lower,
        timestep,
        decay_ps
    ) != "Recovery":

        raise RuntimeError(
            "Zero-charge control failed"
        )

    # Confirm that an upset is bracketed.
    for _ in range(10):

        if resolve_outcome(
            upper,
            timestep,
            decay_ps
        ) == "SEU":

            break

        upper *= 2

    else:

        raise RuntimeError(
            "Unable to bracket Qcrit"
        )

    iterations = 0

    while upper - lower > tolerance:

        midpoint = (lower + upper) / 2

        outcome = resolve_outcome(
            midpoint,
            timestep,
            decay_ps
        )

        if outcome == "SEU":

            upper = midpoint

        elif outcome == "Recovery":

            lower = midpoint

        iterations += 1

    return {
        "timestep_ps": timestep,
        "tolerance_fc": tolerance,
        "decay_ps": decay_ps,
        "lower_fc": lower,
        "upper_fc": upper,
        "qcrit_fc": (lower + upper) / 2,
        "interval_width_fc": upper - lower,
        "iterations": iterations
    }


def circuit_convergence():

    thresholds = load_qcrit_data()

    lower, upper, original_qcrit = get_threshold(
        thresholds,
        DECAY_PS
    )

    settings = [
        (2.0, 0.01),
        (1.0, 0.01),
        (0.5, 0.01),
        (0.5, 0.10),
        (0.5, 0.05)
    ]

    records = []

    for timestep, tolerance in settings:

        print(
            f"\nTimestep: {timestep} ps | "
            f"Tolerance: {tolerance} fC"
        )

        result = extract_qcrit(
            timestep,
            tolerance,
            initial_upper=1.5 * upper
        )

        records.append(result)

        print(
            f"Qcrit: {result['qcrit_fc']:.6f} fC"
        )

        pd.DataFrame(records).to_csv(
            DATA_DIR /
            "circuit_convergence_progress.csv",
            index=False
        )

    df = pd.DataFrame(records)

    reference = df.loc[
        np.isclose(df["timestep_ps"], 0.5)
        & np.isclose(df["tolerance_fc"], 0.01),
        "qcrit_fc"
    ].iloc[0]

    df["relative_difference_percent"] = (
        100 *
        np.abs(df["qcrit_fc"] - reference)
        / reference
    )

    df["step11_qcrit_fc"] = original_qcrit

    df.to_csv(
        DATA_DIR / "circuit_convergence.csv",
        index=False
    )

    timestep_df = df.loc[
        np.isclose(df["tolerance_fc"], 0.01)
    ].sort_values("timestep_ps")

    fig, ax = plt.subplots(
        figsize=(8, 5)
    )

    ax.errorbar(
        timestep_df["timestep_ps"],
        timestep_df["qcrit_fc"],
        yerr=(
            timestep_df["interval_width_fc"] / 2
        ),
        marker="o",
        capsize=5
    )

    ax.set_xlabel(
        "Maximum transient timestep (ps)"
    )

    ax.set_ylabel("Critical charge (fC)")

    ax.set_title("Critical Charge Timestep Convergence")

    ax.grid(alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "timestep_convergence.png",
        dpi=300
    )

    plt.close()

    return df


def spatial_convergence():

    thresholds = load_qcrit_data()

    lower, upper, qcrit = get_threshold(
        thresholds,
        100
    )

    resolutions = [51, 101, 201, 401]

    domain_min = -1.5
    domain_max = 1.5

    domain_width = domain_max - domain_min

    qgen_fc = generated_charge(
        10,
        1.0
    ) * 1e15

    records = []

    for n in resolutions:

        dx = domain_width / n

        positions = (
            domain_min
            + (np.arange(n) + 0.5) * dx
        )

        values = np.array([
            collection_fraction(
                x,
                0,
                50
            )
            for x in positions
        ])

        center_fraction = collection_fraction(
            0,
            0,
            50
        )

        # The centered square and isotropic
        # Gaussian make the overlap separable.
        # F(x,y) = F(x,0)*F(0,y)/F(0,0).

        charge = (
            qgen_fc
            * np.outer(values, values)
            / center_fraction
        )

        area_per_cell = dx ** 2

        recovery = charge <= lower
        upset = charge >= upper

        uncertain = (
            ~recovery & ~upset
        )

        midpoint_upset = charge >= qcrit

        upset_area = (
            np.count_nonzero(upset)
            * area_per_cell
        )

        uncertain_area = (
            np.count_nonzero(uncertain)
            * area_per_cell
        )

        midpoint_area = (
            np.count_nonzero(midpoint_upset)
            * area_per_cell
        )

        records.append({
            "grid_size": n,
            "sample_count": n * n,
            "cell_width_um": dx,
            "upset_area_lower_um2": upset_area,
            "threshold_area_um2": uncertain_area,
            "upset_area_upper_um2":
                upset_area + uncertain_area,
            "midpoint_upset_area_um2":
                midpoint_area,

            "recovery_area_um2":
                np.count_nonzero(recovery)
                * area_per_cell
        })

    df = pd.DataFrame(records)

    reference = df.iloc[-1][
        "midpoint_upset_area_um2"
    ]

    if reference > 0:

        df["relative_difference_percent"] = (
            100 *
            np.abs(
                df["midpoint_upset_area_um2"]
                - reference
            )
            / reference
        )

    else:

        df["relative_difference_percent"] = np.nan

        print(
            "Zero upset area at finest grid. "
            "Relative comparison is undefined."
        )

    df["absolute_difference_um2"] = np.abs(
        df["midpoint_upset_area_um2"]
        - reference
    )

    df.to_csv(
        DATA_DIR / "spatial_convergence.csv",
        index=False
    )

    fig, ax = plt.subplots(
        figsize=(8, 5)
    )

    ax.plot(
        df["grid_size"],
        df["midpoint_upset_area_um2"],
        marker="o",
        label="Midpoint estimate"
    )

    ax.fill_between(
        df["grid_size"],
        df["upset_area_lower_um2"],
        df["upset_area_upper_um2"],
        alpha=0.2,
        label="Qcrit interval"
    )

    ax.set_xlabel("Samples per spatial axis")

    ax.set_ylabel(
        "Modeled sensitive upset area (um2)"
    )

    ax.set_title(
        "Spatial Parameter Grid Convergence"
    )

    ax.grid(alpha=0.3)
    ax.legend()

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "spatial_convergence.png",
        dpi=300
    )

    plt.close()

    return df


if __name__ == "__main__":

    print("\nCIRCUIT NUMERICAL CONVERGENCE")
    print("=" * 50)

    circuit_df = circuit_convergence()

    print(
        circuit_df.to_string(index=False)
    )

    print("\nSPATIAL GRID CONVERGENCE")
    print("=" * 50)

    spatial_df = spatial_convergence()

    print(
        spatial_df.to_string(index=False)
    )

    print("\nAll convergence tests completed.")
