
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from experiments.qcrit_search import find_qcrit


# Project paths
ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "results" / "data"
FIGURE_DIR = ROOT / "results" / "figures"

DATA_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


# Experimental parameters
RISE_PS = 10

DECAY_VALUES = [25, 50, 100, 200, 300, 500]

TOLERANCE_FC = 0.1

COARSE_CHARGES = (
    0, 1, 5, 10, 20, 50, 100, 200
)


def peak_current_ua(charge_fc, rise_ps, decay_ps):
    """
    Calculate the analytical peak current
    of a double-exponential pulse in uA.
    """

    peak_time_ps = (
        rise_ps * decay_ps
        / (decay_ps - rise_ps)
        * np.log(decay_ps / rise_ps)
    )

    peak_current = (
        charge_fc * 1000
        / (decay_ps - rise_ps)
        * (
            np.exp(-peak_time_ps / decay_ps)
            - np.exp(-peak_time_ps / rise_ps)
        )
    )

    return peak_current


def run_duration_sweep():
    """
    Extract critical charge for multiple
    current pulse decay constants.
    """

    records = []
    histories = []

    for decay_ps in DECAY_VALUES:

        print("\n" + "=" * 50)

        print(
            f"DECAY TIME CONSTANT: {decay_ps} ps"
        )

        print("=" * 50)

        # Extract critical charge
        result = find_qcrit(
            rise_ps=RISE_PS,
            decay_ps=decay_ps,
            tolerance_fc=TOLERANCE_FC,
            coarse_charges=COARSE_CHARGES
        )

        qcrit = result["estimate_fc"]

        # Calculate peak current at estimated Qcrit
        peak = peak_current_ua(
            qcrit,
            RISE_PS,
            decay_ps
        )

        # Record numerical results
        records.append({
            "rise_ps": RISE_PS,
            "decay_ps": decay_ps,
            "lower_fc": result["lower_fc"],
            "upper_fc": result["upper_fc"],
            "qcrit_fc": qcrit,
            "half_width_fc": result["half_width_fc"],
            "peak_current_ua": peak,
            "simulations": len(result["history"])
        })

        # Preserve search history
        histories.append(
            result["history"].copy()
        )

        # Save threshold boundary waveforms
        for label, key in [
            ("recovery", "low_result"),
            ("upset", "high_result")
        ]:

            simulation = result[key]

            waveform = pd.DataFrame({
                "time_s": simulation["time_s"],
                "q_v": simulation["q"],
                "qb_v": simulation["qb"],
                "current_a": simulation["current_a"]
            })

            waveform.to_csv(
                DATA_DIR /
                f"pulse_{decay_ps}ps_{label}.csv",
                index=False
            )

        # Save completed experiments immediately
        pd.DataFrame(records).to_csv(
            DATA_DIR / "pulse_duration_summary.csv",
            index=False
        )

        pd.concat(
            histories,
            ignore_index=True
        ).to_csv(
            DATA_DIR / "pulse_duration_history.csv",
            index=False
        )

        print(
            f"\nEstimated Qcrit: {qcrit:.4f} fC"
        )

    return pd.DataFrame(records)


def plot_results(df):

    # Figure 1: Critical charge vs decay constant
    plt.figure(figsize=(9, 6))

    plt.errorbar(
        df["decay_ps"],
        df["qcrit_fc"],
        yerr=df["half_width_fc"],
        marker="o",
        linewidth=2,
        capsize=5,
        color="royalblue",
        label="Estimated Qcrit"
    )

    plt.xlabel("Decay time constant (ps)")
    plt.ylabel("Critical charge (fC)")

    plt.title(
        "Influence of Current Pulse Duration "
        "on SRAM Critical Charge"
    )

    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "qcrit_vs_duration.png",
        dpi=300
    )

    plt.close()

    # Figure 2: Peak current at estimated Qcrit
    plt.figure(figsize=(9, 6))

    plt.plot(
        df["decay_ps"],
        df["peak_current_ua"],
        marker="o",
        linewidth=2,
        color="purple"
    )

    plt.xlabel("Decay time constant (ps)")
    plt.ylabel("Peak current at Qcrit (uA)")

    plt.title(
        "Critical-Pulse Peak Current "
        "vs Decay Time Constant"
    )

    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "critical_peak_current.png",
        dpi=300
    )

    plt.close()

    # Figure 3: Compare pulses at equal charge
    time_ps = np.linspace(0, 2500, 5001)

    fixed_charge_fc = 10

    plt.figure(figsize=(10, 6))

    for decay_ps in DECAY_VALUES:

        current_ua = (
            fixed_charge_fc * 1000
            / (decay_ps - RISE_PS)
            * (
                np.exp(-time_ps / decay_ps)
                - np.exp(-time_ps / RISE_PS)
            )
        )

        plt.plot(
            time_ps,
            current_ua,
            label=f"{decay_ps} ps"
        )

    plt.xlabel("Time after strike (ps)")
    plt.ylabel("Current (uA)")

    plt.title(
        "Double-Exponential Pulses "
        "at Equal Injected Charge (10 fC)"
    )

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "pulse_duration_comparison.png",
        dpi=300
    )

    plt.close()

    # Figure 4: Compare SRAM voltage responses
    # at the upset boundary of each experiment

    fig, axes = plt.subplots(
        3, 2,
        figsize=(12, 10)
    )

    for ax, decay_ps in zip(
        axes.flat,
        DECAY_VALUES
    ):

        waveform = pd.read_csv(
            DATA_DIR /
            f"pulse_{decay_ps}ps_upset.csv"
        )

        time_ns = waveform["time_s"] * 1e9

        ax.plot(
            time_ns,
            waveform["q_v"],
            label="Q"
        )

        ax.plot(
            time_ns,
            waveform["qb_v"],
            label="QB"
        )

        ax.axvline(
            1,
            color="gray",
            linestyle="--"
        )

        upper_charge = df.loc[
            df["decay_ps"] == decay_ps,
            "upper_fc"
        ].iloc[0]

        ax.set_title(
            f"TF = {decay_ps} ps | "
            f"Qinj = {upper_charge:.3f} fC"
        )

        ax.set_xlabel("Time (ns)")
        ax.set_ylabel("Voltage (V)")
        ax.legend()
        ax.grid(alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "duration_sram_responses.png",
        dpi=300
    )

    plt.show()


if __name__ == "__main__":

    results = run_duration_sweep()

    print("\nPULSE DURATION EXPERIMENT")
    print("=" * 50)

    print(
        results.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    # Calculate relative change
    first_qcrit = results["qcrit_fc"].iloc[0]
    last_qcrit = results["qcrit_fc"].iloc[-1]

    relative_change = (
        (last_qcrit - first_qcrit)
        / first_qcrit * 100
    )

    print(
        f"\nQcrit change from 25 ps to 500 ps: "
        f"{relative_change:.2f}%"
    )

    print(
        f"Total simulations: "
        f"{results['simulations'].sum()}"
    )

    plot_results(results)
