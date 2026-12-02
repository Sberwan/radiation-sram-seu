
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from integration.radiation_to_sram import (
    simulate_radiation_event
)


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "results" / "data"
FIGURE_DIR = ROOT / "results" / "figures"

DATA_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


EXPERIMENTS = [
    {
        "name": "zero_radiation",
        "let": 0
    },
    {
        "name": "reference",
        "let": 10
    },
    {
        "name": "higher_let",
        "let": 20
    },
    {
        "name": "off_center",
        "let": 10,
        "x0": 0.5
    },
    {
        "name": "greater_diffusion",
        "let": 10,
        "diffusion_time_ps": 200
    },
    {
        "name": "short_pulse",
        "let": 10,
        "decay_ps": 25
    },
    {
        "name": "long_pulse",
        "let": 10,
        "decay_ps": 500
    }
]


def run_experiments():

    records = []
    results = {}

    for experiment in EXPERIMENTS:

        # Copy experiment configuration
        parameters = experiment.copy()

        name = parameters.pop("name")

        print(f"\nRunning: {name}")

        # Execute the integrated model
        result = simulate_radiation_event(
            **parameters
        )

        physics = result["physics"]
        electrical = result["electrical"]

        # Combine scalar results
        record = {
            "experiment": name,
            **physics
        }

        for key, value in electrical.items():

            if not isinstance(value, np.ndarray):
                record[key] = value

        records.append(record)

        results[name] = result

        # Preserve electrical waveforms
        waveform = pd.DataFrame({
            "time_s": electrical["time_s"],
            "q_v": electrical["q"],
            "qb_v": electrical["qb"],
            "current_a": electrical["current_a"]
        })

        waveform.to_csv(
            DATA_DIR / f"integrated_{name}.csv",
            index=False
        )

        # Save completed results
        pd.DataFrame(records).to_csv(
            DATA_DIR / "integration_summary.csv",
            index=False
        )

        print(
            f"Effective charge: "
            f"{physics['collected_charge_fc']:.4f} fC"
        )

        print(
            f"Outcome: {electrical['outcome']}"
        )

    return pd.DataFrame(records), results


def verify_experiments(results):

    zero = results["zero_radiation"]
    reference = results["reference"]
    higher = results["higher_let"]
    off_center = results["off_center"]
    diffusion = results["greater_diffusion"]
    short = results["short_pulse"]
    long = results["long_pulse"]

    def charge(result):

        return result["physics"][
            "collected_charge_fc"
        ]

    checks = {
        "Zero radiation produces zero charge":
            np.isclose(charge(zero), 0),

        "Zero radiation preserves SRAM state":
            zero["electrical"]["outcome"]
            == "Recovery",

        "Doubling LET doubles effective charge":
            np.isclose(
                charge(higher),
                2 * charge(reference)
            ),

        "Off-center strike reduces overlap":
            charge(off_center)
            < charge(reference),

        "Greater centered diffusion reduces overlap":
            charge(diffusion)
            < charge(reference),

        "Short pulse preserves effective charge":
            np.isclose(
                charge(short),
                charge(reference)
            ),

        "Long pulse preserves effective charge":
            np.isclose(
                charge(long),
                charge(reference)
            )
    }

    print("\nINTEGRATION VERIFICATION")
    print("=" * 50)

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"{status}: {name}")

    if not all(checks.values()):
        raise RuntimeError(
            "One or more integration checks failed"
        )

    print("\nAll integration checks passed.")


def plot_experiments(df, results):

    # Figure 1: Effective charge by experiment
    colors = {
        "Recovery": "seagreen",
        "SEU": "indianred",
        "Unresolved": "gray"
    }

    bar_colors = [
        colors[outcome]
        for outcome in df["outcome"]
    ]

    fig, ax = plt.subplots(figsize=(11, 6))

    bars = ax.bar(
        df["experiment"],
        df["collected_charge_fc"],
        color=bar_colors
    )

    for bar, outcome in zip(
        bars,
        df["outcome"]
    ):

        ax.annotate(
            outcome,
            (
                bar.get_x() + bar.get_width() / 2,
                bar.get_height()
            ),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            fontsize=9
        )

    ax.set_ylabel("Effective injected charge (fC)")

    ax.set_title(
        "Integrated Radiation-to-SRAM Experiments"
    )

    ax.tick_params(axis="x", rotation=25)

    ax.margins(y=0.2)

    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "integration_experiments.png",
        dpi=300
    )

    plt.close()

    # Figure 2: Compare equal-charge pulse shapes
    fig, axes = plt.subplots(
        3, 2,
        figsize=(12, 10)
    )

    names = [
        "short_pulse",
        "reference",
        "long_pulse"
    ]

    for i, name in enumerate(names):

        electrical = results[name]["electrical"]

        time_ns = electrical["time_s"] * 1e9

        current_ua = (
            electrical["current_a"] * 1e6
        )

        decay = electrical["decay_ps"]

        # Current waveform
        axes[i, 0].plot(
            time_ns,
            current_ua,
            color="purple"
        )

        axes[i, 0].set_title(
            f"Current | TF = {decay:g} ps"
        )

        axes[i, 0].set_ylabel("Current (uA)")

        # SRAM voltage waveform
        axes[i, 1].plot(
            time_ns,
            electrical["q"],
            label="Q"
        )

        axes[i, 1].plot(
            time_ns,
            electrical["qb"],
            label="QB"
        )

        axes[i, 1].set_title(
            electrical["outcome"]
        )

        axes[i, 1].set_ylabel("Voltage (V)")
        axes[i, 1].legend()

        for ax in axes[i]:

            ax.axvline(
                1,
                color="gray",
                linestyle="--"
            )

            ax.set_xlabel("Time (ns)")
            ax.grid(alpha=0.3)

    # Use a common current scale for comparison
    max_current = max(
        results[name]["electrical"]["peak_current_ua"]
        for name in names
    )

    for ax in axes[:, 0]:
        ax.set_ylim(
            -0.02 * max_current,
            1.1 * max_current
        )

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "integrated_pulse_comparison.png",
        dpi=300
    )

    plt.show()


if __name__ == "__main__":

    df, results = run_experiments()

    print("\nEXPERIMENTAL SUMMARY")
    print("=" * 50)

    print(
        df[[
            "experiment",
            "generated_charge_fc",
            "collected_charge_fc",
            "decay_ps",
            "outcome"
        ]].to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}"
        )
    )

    verify_experiments(results)

    plot_experiments(df, results)
