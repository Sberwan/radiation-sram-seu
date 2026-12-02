
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from circuit.sram_simulator import simulate_sram


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "results" / "data"
FIGURE_DIR = ROOT / "results" / "figures"


def find_qcrit(
    rise_ps=10,
    decay_ps=100,
    tolerance_fc=0.1,
    coarse_charges=(0, 1, 5, 10, 20, 50, 100)
):
    """
    Estimate the critical charge interval using
    a coarse sweep followed by binary search.
    """

    if not np.isfinite(tolerance_fc) or tolerance_fc <= 0:
        raise ValueError("Tolerance must be positive")

    history = []

    def evaluate(charge_fc, phase):

        result = simulate_sram(
            charge_fc,
            rise_ps,
            decay_ps
        )

        # Keep scalar results for the experimental log
        record = {
            key: value
            for key, value in result.items()
            if not isinstance(value, np.ndarray)
        }

        record["phase"] = phase
        record["iteration"] = len(history) + 1

        history.append(record)

        print(
            f"{phase:7s} | "
            f"{charge_fc:10.4f} fC | "
            f"{result['outcome']}"
        )

        return result

    # 1. Perform the coarse charge sweep
    coarse_results = []

    for charge in sorted(set(coarse_charges)):

        result = evaluate(charge, "Coarse")
        coarse_results.append(result)

    # 2. Verify the negative control
    if (
        coarse_results[0]["charge_fc"] != 0
        or coarse_results[0]["outcome"] != "Recovery"
    ):
        raise RuntimeError("Zero-charge control failed")

    # 3. Check for unresolved coarse results
    if any(
        r["outcome"] == "Unresolved"
        for r in coarse_results
    ):
        raise RuntimeError(
            "Unresolved coarse simulation. "
            "Investigate before binary search."
        )

    # 4. Check sampled monotonicity
    upset_seen = False

    for result in coarse_results:

        if result["outcome"] == "SEU":
            upset_seen = True

        elif upset_seen:
            raise RuntimeError(
                "Non-monotonic response detected"
            )

    # 5. Find the initial search interval
    recovery = [
        r for r in coarse_results
        if r["outcome"] == "Recovery"
    ]

    upsets = [
        r for r in coarse_results
        if r["outcome"] == "SEU"
    ]

    if not upsets:
        raise RuntimeError(
            "No upset found in the coarse sweep"
        )

    low_result = recovery[-1]
    high_result = upsets[0]

    low = low_result["charge_fc"]
    high = high_result["charge_fc"]

    print("\nINITIAL SEARCH INTERVAL")
    print(f"{low:.4f} to {high:.4f} fC\n")

    # 6. Perform binary search
    while high - low > tolerance_fc:

        midpoint = (low + high) / 2

        result = evaluate(midpoint, "Binary")

        if result["outcome"] == "SEU":

            high = midpoint
            high_result = result

        elif result["outcome"] == "Recovery":

            low = midpoint
            low_result = result

        else:
            raise RuntimeError(
                "Unresolved state near threshold. "
                "Increase settling time and investigate."
            )

    # 7. Calculate the threshold estimate
    estimate = (low + high) / 2
    half_width = (high - low) / 2

    return {
        "rise_ps": rise_ps,
        "decay_ps": decay_ps,
        "lower_fc": low,
        "upper_fc": high,
        "estimate_fc": estimate,
        "half_width_fc": half_width,
        "history": pd.DataFrame(history),
        "low_result": low_result,
        "high_result": high_result
    }


def save_results(result):

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    # Save every simulation's numerical summary
    history = result["history"]

    history.to_csv(
        DATA_DIR / "qcrit_search.csv",
        index=False
    )

    # Save the final critical charge interval
    summary = {
        key: result[key]
        for key in [
            "rise_ps",
            "decay_ps",
            "lower_fc",
            "upper_fc",
            "estimate_fc",
            "half_width_fc"
        ]
    }

    pd.DataFrame([summary]).to_csv(
        DATA_DIR / "qcrit_summary.csv",
        index=False
    )

    # Preserve waveforms at both threshold bounds
    for label, simulation in [
        ("recovery", result["low_result"]),
        ("upset", result["high_result"])
    ]:

        waveform = pd.DataFrame({
            "time_s": simulation["time_s"],
            "q_v": simulation["q"],
            "qb_v": simulation["qb"],
            "current_a": simulation["current_a"]
        })

        waveform.to_csv(
            DATA_DIR / f"qcrit_{label}_waveform.csv",
            index=False
        )

    # Plot the tested charges and outcomes
    plt.figure(figsize=(10, 5))

    for outcome, color, level in [
        ("Recovery", "green", 0),
        ("SEU", "red", 1)
    ]:

        subset = history[
            history["outcome"] == outcome
        ]

        plt.scatter(
            subset["charge_fc"],
            np.full(len(subset), level),
            color=color,
            label=outcome,
            s=45
        )

    plt.axvspan(
        result["lower_fc"],
        result["upper_fc"],
        color="gray",
        alpha=0.25,
        label="Critical charge interval"
    )

    plt.axvline(
        result["estimate_fc"],
        color="black",
        linestyle="--"
    )

    plt.yticks([0, 1], ["Recovery", "SEU"])

    plt.xlabel("Injected charge (fC)")
    plt.ylabel("SRAM outcome")
    plt.title("Critical Charge Extraction")

    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "qcrit_search.png",
        dpi=300
    )

    plt.close()

    # Plot voltage waveforms near the threshold
    fig, axes = plt.subplots(
        2, 1,
        figsize=(10, 7),
        sharex=True
    )

    for ax, key, title in [
        (axes[0], "low_result", "Recovery"),
        (axes[1], "high_result", "Single Event Upset")
    ]:

        simulation = result[key]

        time_ns = simulation["time_s"] * 1e9

        ax.plot(time_ns, simulation["q"], label="Q")
        ax.plot(time_ns, simulation["qb"], label="QB")

        ax.axvline(
            1,
            color="gray",
            linestyle="--"
        )

        ax.set_title(
            f"{title}: "
            f"{simulation['charge_fc']:.4f} fC"
        )

        ax.set_ylabel("Voltage (V)")
        ax.legend()
        ax.grid(alpha=0.3)

    axes[1].set_xlabel("Time (ns)")

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "qcrit_boundary.png",
        dpi=300
    )

    plt.show()


if __name__ == "__main__":

    result = find_qcrit(
    tolerance_fc=0.01
)

    print("\nCRITICAL CHARGE EXTRACTION")
    print("--------------------------")

    print(
        f"Lower bound: "
        f"{result['lower_fc']:.4f} fC"
    )

    print(
        f"Upper bound: "
        f"{result['upper_fc']:.4f} fC"
    )

    print(
        f"Estimated Qcrit: "
        f"{result['estimate_fc']:.4f} fC"
    )

    print(
        f"Interval half-width: "
        f"{result['half_width_fc']:.4f} fC"
    )

    print(
        f"Total simulations: "
        f"{len(result['history'])}"
    )

    save_results(result)
