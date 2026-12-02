
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from integration.radiation_to_sram import (
    simulate_radiation_event,
    calculate_radiation_charge
)

from experiments.seu_condition_maps import (
    load_qcrit_data,
    get_threshold,
    classify_charge
)


ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "results" / "data"
FIGURE_DIR = ROOT / "results" / "figures"

DATA_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


CLASS_NAMES = {
    0: "Recovery",
    1: "Threshold interval",
    2: "SEU"
}


def verify_case(
    name,
    let,
    x0,
    y0,
    diffusion_ps,
    decay_ps,
    thresholds
):

    lower, upper, qcrit = get_threshold(
        thresholds,
        decay_ps
    )

    physics = calculate_radiation_charge(
        let=let,
        track_um=1.0,
        x0=x0,
        y0=y0,
        diffusion_time_ps=diffusion_ps
    )

    qcol = physics["collected_charge_fc"]

    predicted = CLASS_NAMES[
        int(classify_charge(
            qcol,
            lower,
            upper
        ))
    ]

    record = {
        "test": name,
        "let": let,
        "x_um": x0,
        "y_um": y0,
        "diffusion_ps": diffusion_ps,
        "rise_ps": 10.0,
        "decay_ps": decay_ps,
        "effective_charge_fc": qcol,
        "lower_fc": lower,
        "upper_fc": upper,
        "qcrit_fc": qcrit,
        "charge_ratio": qcol / qcrit,
        "predicted": predicted
    }

    # Preserve out-of-range tests explicitly.
    if not np.isfinite(let) or let > 100:

        record.update({
            "actual": "Not simulated",
            "agreement": "Outside LET range"
        })

        return record

    result = simulate_radiation_event(
        let=let,
        track_um=1.0,
        x0=x0,
        y0=y0,
        diffusion_time_ps=diffusion_ps,
        rise_ps=10,
        decay_ps=decay_ps
    )

    electrical = result["electrical"]

    actual = electrical["outcome"]

    if actual not in [
        "Recovery",
        "SEU",
        "Unresolved"
    ]:
        raise ValueError(
            f"Unexpected outcome: {actual}"
        )

    if predicted == "Threshold interval":

        agreement = "Threshold case"

    elif actual == "Unresolved":

        agreement = "Unresolved"

    elif predicted == actual:

        agreement = "Match"

    else:

        agreement = "Mismatch"

    record.update({
        "actual": actual,
        "agreement": agreement,
        "measured_charge_fc":
            electrical["measured_charge_fc"],
        "charge_error_fc":
            electrical["measured_charge_fc"] - qcol,
        "final_q_v":
            electrical["final_q_v"],
        "final_qb_v":
            electrical["final_qb_v"]
    })

    # Preserve waveform data.
    waveform = pd.DataFrame({
        "time_s": electrical["time_s"],
        "q_v": electrical["q"],
        "qb_v": electrical["qb"],
        "current_a": electrical["current_a"]
    })

    waveform.to_csv(
        DATA_DIR / f"verification_{name}.csv",
        index=False
    )

    return record


def run_verification():

    thresholds = load_qcrit_data()

    records = []

    # Zero-radiation control.
    records.append(
        verify_case(
            "zero_radiation",
            0,
            0,
            0,
            50,
            100,
            thresholds
        )
    )

    for _, row in thresholds.iterrows():

        decay = float(row["decay_ps"])
        lower = float(row["lower_fc"])
        upper = float(row["upper_fc"])

        midpoint = (lower + upper) / 2

        # name, target charge, x, y, diffusion
        cases = [
            ("below", 0.50 * lower, 0, 0, 50),

            ("near_below", 0.95 * lower,
             0.2, 0, 50),

            ("boundary", midpoint,
             0.3, 0.1, 100),

            ("near_above", 1.05 * upper,
             0.2, 0, 50),

            ("above", 1.50 * upper,
             0, 0, 100)
        ]

        for name, target, x, y, diffusion in cases:

            unit_result = calculate_radiation_charge(
                let=1,
                track_um=1.0,
                x0=x,
                y0=y,
                diffusion_time_ps=diffusion
            )

            charge_per_let = unit_result[
                "collected_charge_fc"
            ]

            if charge_per_let <= 0:

                raise RuntimeError(
                    "Cannot construct target charge"
                )

            test_let = target / charge_per_let

            test_name = f"tf{decay:g}_{name}"

            print(f"\nRunning {test_name}")
            print(f"LET: {test_let:.4f}")

            record = verify_case(
                test_name,
                test_let,
                x,
                y,
                diffusion,
                decay,
                thresholds
            )

            records.append(record)

            print(
                f"Predicted: {record['predicted']}"
            )

            print(
                f"Actual: {record['actual']}"
            )

            print(
                f"Result: {record['agreement']}"
            )

            pd.DataFrame(records).to_csv(
                DATA_DIR /
                "integrated_verification.csv",
                index=False
            )

    return pd.DataFrame(records)


def summarize_verification(df):

    matches = (
        df["agreement"] == "Match"
    ).sum()

    mismatches = (
        df["agreement"] == "Mismatch"
    ).sum()

    unresolved = (
        df["agreement"] == "Unresolved"
    ).sum()

    boundary = (
        df["agreement"] == "Threshold case"
    ).sum()

    skipped = (
        df["agreement"] == "Outside LET range"
    ).sum()

    definite = matches + mismatches + unresolved

    agreement_rate = (
        100 * matches / definite
        if definite else np.nan
    )

    print("\nVERIFICATION SUMMARY")
    print("=" * 45)

    print(f"Designed cases: {len(df)}")
    print(f"Matches: {matches}")
    print(f"Mismatches: {mismatches}")
    print(f"Unresolved definite cases: {unresolved}")
    print(f"Threshold cases: {boundary}")
    print(f"Outside LET range: {skipped}")

    print(
        f"Definite prediction agreement: "
        f"{agreement_rate:.2f}%"
    )

    problems = df.loc[
        df["agreement"].isin([
            "Mismatch",
            "Unresolved"
        ])
    ]

    if not problems.empty:

        print("\nCASES REQUIRING INVESTIGATION")

        print(problems.to_string(index=False))

    summary = pd.DataFrame([{
        "designed_cases": len(df),
        "matches": matches,
        "mismatches": mismatches,
        "unresolved_definite": unresolved,
        "threshold_cases": boundary,
        "outside_range": skipped,
        "agreement_percent": agreement_rate
    }])

    summary.to_csv(
        DATA_DIR / "verification_summary.csv",
        index=False
    )


def plot_verification(df):

    simulated = df.loc[
        df["actual"] != "Not simulated"
    ].copy()

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    styles = {
        "Recovery": ("seagreen", "o"),
        "SEU": ("indianred", "^"),
        "Unresolved": ("gray", "s")
    }

    for outcome, (color, marker) in styles.items():

        subset = simulated.loc[
            simulated["actual"] == outcome
        ]

        ax.scatter(
            subset["charge_ratio"],
            subset["decay_ps"],
            color=color,
            marker=marker,
            s=65,
            label=outcome,
            edgecolors="black",
            linewidths=0.4
        )

    ax.axvline(
        1,
        color="black",
        linestyle="--",
        label="Estimated Qcrit"
    )

    ax.set_xlabel(
        "Effective charge / Critical charge"
    )

    ax.set_ylabel(
        "Current decay constant (ps)"
    )

    ax.set_title(
        "Direct ngspice Verification "
        "of Threshold Predictions"
    )

    ax.grid(alpha=0.3)
    ax.legend()

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "integrated_verification.png",
        dpi=300
    )

    plt.close()


if __name__ == "__main__":

    df = run_verification()

    summarize_verification(df)

    plot_verification(df)
