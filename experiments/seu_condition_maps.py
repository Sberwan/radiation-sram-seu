
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch, Rectangle

from radiation.energy_deposition import generated_charge

from radiation.charge_diffusion import (
    collection_fraction,
    X_MIN,
    X_MAX,
    Y_MIN,
    Y_MAX
)


# ==========================================
# 1. PROJECT PATHS
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "results" / "data"
FIGURE_DIR = ROOT / "results" / "figures"

DATA_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. EXPERIMENTAL PARAMETERS
# ==========================================

TRACK_UM = 1.0

RISE_PS = 10.0
REFERENCE_DECAY_PS = 100.0
REFERENCE_DIFFUSION_PS = 50.0

REFERENCE_LET = 10.0

LET_VALUES = np.linspace(0, 100, 201)

DISTANCE_VALUES = np.linspace(0, 2, 201)

DIFFUSION_VALUES = np.linspace(0, 500, 201)

SPATIAL_VALUES = np.linspace(-1.5, 1.5, 201)


# ==========================================
# 3. LOAD CRITICAL CHARGE RESULTS
# ==========================================

def load_qcrit_data():

    df = pd.read_csv(
        DATA_DIR / "pulse_duration_summary.csv"
    )

    required = [
        "rise_ps",
        "decay_ps",
        "lower_fc",
        "upper_fc",
        "qcrit_fc"
    ]

    if not all(c in df.columns for c in required):

        raise ValueError(
            "Missing critical charge columns"
        )

    df = df.loc[
        np.isclose(df["rise_ps"], RISE_PS)
    ].copy()

    df = df.sort_values("decay_ps")

    if df.empty:
        raise ValueError("No matching pulse data")

    if not np.isfinite(df[required].to_numpy()).all():
        raise ValueError("Non-finite threshold data")

    if df["decay_ps"].duplicated().any():
        raise ValueError("Duplicate decay constants")

    if not (df["decay_ps"] > RISE_PS).all():
        raise ValueError("Invalid pulse constants")

    if not (df["lower_fc"] >= 0).all():
        raise ValueError("Invalid lower charge bound")

    if not (
        df["lower_fc"] < df["upper_fc"]
    ).all():
        raise ValueError("Invalid Qcrit intervals")

    if not (
        (df["qcrit_fc"] >= df["lower_fc"])
        & (df["qcrit_fc"] <= df["upper_fc"])
        & (df["qcrit_fc"] > 0)
    ).all():
        raise ValueError("Invalid Qcrit estimates")

    return df


def get_threshold(df, decay_ps):

    matches = df.loc[
        np.isclose(df["decay_ps"], decay_ps)
    ]

    if len(matches) != 1:

        raise ValueError(
            f"No unique threshold for {decay_ps} ps"
        )

    row = matches.iloc[0]

    return (
        float(row["lower_fc"]),
        float(row["upper_fc"]),
        float(row["qcrit_fc"])
    )


# ==========================================
# 4. EFFECTIVE CHARGE MODEL
# ==========================================

def effective_charge_fc(
    let,
    x0,
    y0,
    diffusion_ps
):

    qgen_fc = generated_charge(
        let,
        TRACK_UM
    ) * 1e15

    fraction = collection_fraction(
        x0,
        y0,
        diffusion_ps
    )

    return qgen_fc * fraction


# ==========================================
# 5. CLASSIFY PREDICTED OUTCOME
# ==========================================

def classify_charge(qcol, lower, upper):

    qcol = np.asarray(qcol)

    if not np.isfinite(qcol).all():
        raise ValueError("Non-finite charge")

    if np.any(qcol < 0):
        raise ValueError("Negative charge")

    return np.where(
        qcol <= lower,
        0,
        np.where(
            qcol >= upper,
            2,
            1
        )
    )


# Classification:
# 0 = Predicted recovery
# 1 = Threshold interval
# 2 = Predicted SEU


COLORS = [
    "#408F83",
    "#E5B94F",
    "#C96552"
]

CMAP = ListedColormap(COLORS)

NORM = BoundaryNorm(
    [-0.5, 0.5, 1.5, 2.5],
    CMAP.N
)

LEGEND = [
    Patch(
        color=COLORS[0],
        label="Predicted recovery"
    ),
    Patch(
        color=COLORS[1],
        label="Threshold interval"
    ),
    Patch(
        color=COLORS[2],
        label="Predicted SEU"
    )
]


# ==========================================
# 6. SAVE MAP DATA
# ==========================================

def save_map_data(
    filename,
    x_name,
    y_name,
    X,
    Y,
    charge,
    lower,
    upper,
    qcrit
):

    shape = charge.shape

    lower_grid = np.broadcast_to(lower, shape)
    upper_grid = np.broadcast_to(upper, shape)
    qcrit_grid = np.broadcast_to(qcrit, shape)

    states = classify_charge(
        charge,
        lower,
        upper
    )

    names = np.array([
        "Predicted recovery",
        "Threshold interval",
        "Predicted SEU"
    ])

    df = pd.DataFrame({
        x_name: X.ravel(),
        y_name: Y.ravel(),
        "effective_charge_fc": charge.ravel(),
        "lower_fc": lower_grid.ravel(),
        "upper_fc": upper_grid.ravel(),
        "qcrit_fc": qcrit_grid.ravel(),
        "charge_ratio": (
            charge / qcrit_grid
        ).ravel(),
        "classification": names[states.ravel()]
    })

    df.to_csv(
        DATA_DIR / filename,
        index=False
    )

    print(f"Saved: {filename}")
    print(f"Parameter combinations: {len(df):,}")

    return states


# ==========================================
# 7. GENERIC MAP PLOTTING
# ==========================================

def plot_map(
    X,
    Y,
    states,
    ratio,
    xlabel,
    ylabel,
    title,
    filename,
    subtitle,
    spatial=False
):

    fig, ax = plt.subplots(
        figsize=(9, 7)
    )

    ax.pcolormesh(
        X,
        Y,
        states,
        cmap=CMAP,
        norm=NORM,
        shading="auto"
    )

    # Midpoint threshold boundary
    if np.min(ratio) < 1 < np.max(ratio):

        ax.contour(
            X,
            Y,
            ratio,
            levels=[1],
            colors="black",
            linewidths=1.2
        )

    if spatial:

        ax.add_patch(
            Rectangle(
                (X_MIN, Y_MIN),
                X_MAX - X_MIN,
                Y_MAX - Y_MIN,
                fill=False,
                edgecolor="black",
                linestyle="--",
                linewidth=1.5
            )
        )

        ax.set_aspect("equal")

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)

    ax.set_title(
        title,
        fontsize=13,
        fontweight="bold"
    )

    ax.legend(
        handles=LEGEND,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
        ncol=3,
        fontsize=8
    )

    fig.text(
        0.5,
        0.025,
        subtitle,
        ha="center",
        fontsize=8
    )

    plt.tight_layout(
        rect=[0, 0.09, 1, 1]
    )

    plt.savefig(
        FIGURE_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# ==========================================
# 8. MAP 1: LET VS STRIKE POSITION
# ==========================================

def map_let_position(thresholds):

    lower, upper, qcrit = get_threshold(
        thresholds,
        REFERENCE_DECAY_PS
    )

    X, Y = np.meshgrid(
        DISTANCE_VALUES,
        LET_VALUES
    )

    # Strike moves along the X axis.
    # Y position remains zero.
    fractions = np.array([
        collection_fraction(
            x,
            0,
            REFERENCE_DIFFUSION_PS
        )
        for x in DISTANCE_VALUES
    ])

    qgen = np.array([
        generated_charge(
            let,
            TRACK_UM
        ) * 1e15
        for let in LET_VALUES
    ])

    charge = qgen[:, None] * fractions[None, :]

    states = save_map_data(
        "map_let_position.csv",
        "x_position_um",
        "let",
        X,
        Y,
        charge,
        lower,
        upper,
        qcrit
    )

    plot_map(
        X,
        Y,
        states,
        charge / qcrit,
        "Strike X position (um)",
        "LET (MeV cm2/mg)",
        "SEU Conditions: LET vs Strike Position",
        "map_let_position.png",
        "Diffusion = 50 ps | TF = 100 ps | Track = 1 um"
    )


# ==========================================
# 9. MAP 2: LET VS DIFFUSION TIME
# ==========================================

def map_let_diffusion(thresholds):

    lower, upper, qcrit = get_threshold(
        thresholds,
        REFERENCE_DECAY_PS
    )

    X, Y = np.meshgrid(
        DIFFUSION_VALUES,
        LET_VALUES
    )

    fractions = np.array([
        collection_fraction(
            0,
            0,
            t
        )
        for t in DIFFUSION_VALUES
    ])

    qgen = np.array([
        generated_charge(
            let,
            TRACK_UM
        ) * 1e15
        for let in LET_VALUES
    ])

    charge = qgen[:, None] * fractions[None, :]

    states = save_map_data(
        "map_let_diffusion.csv",
        "diffusion_time_ps",
        "let",
        X,
        Y,
        charge,
        lower,
        upper,
        qcrit
    )

    plot_map(
        X,
        Y,
        states,
        charge / qcrit,
        "Effective diffusion time (ps)",
        "LET (MeV cm2/mg)",
        "SEU Conditions: LET vs Diffusion Time",
        "map_let_diffusion.png",
        "Centered strike | TF = 100 ps | Track = 1 um"
    )


# ==========================================
# 10. MAP 3: LET VS PULSE DURATION
# ==========================================

def map_let_duration(thresholds):

    # Use only simulated decay constants.
    # No threshold interpolation.

    decay_values = thresholds[
        "decay_ps"
    ].to_numpy()

    lower = thresholds[
        "lower_fc"
    ].to_numpy()[None, :]

    upper = thresholds[
        "upper_fc"
    ].to_numpy()[None, :]

    qcrit = thresholds[
        "qcrit_fc"
    ].to_numpy()[None, :]

    X, Y = np.meshgrid(
        decay_values,
        LET_VALUES
    )

    fraction = collection_fraction(
        0,
        0,
        REFERENCE_DIFFUSION_PS
    )

    qgen = np.array([
        generated_charge(
            let,
            TRACK_UM
        ) * 1e15
        for let in LET_VALUES
    ])

    charge = np.broadcast_to(
        qgen[:, None] * fraction,
        X.shape
    )

    states = save_map_data(
        "map_let_duration.csv",
        "decay_ps",
        "let",
        X,
        Y,
        charge,
        lower,
        upper,
        qcrit
    )

    # Discrete columns for measured pulse settings.
    # Equal column widths do not imply equal time gaps.

    fig, ax = plt.subplots(
        figsize=(9, 7)
    )

    ax.imshow(
        states,
        origin="lower",
        aspect="auto",
        extent=[
            -0.5,
            len(decay_values) - 0.5,
            LET_VALUES[0],
            LET_VALUES[-1]
        ],
        cmap=CMAP,
        norm=NORM,
        interpolation="nearest"
    )

    ax.set_xticks(
        np.arange(len(decay_values)),
        [f"{d:g}" for d in decay_values]
    )

    charge_per_let = (
        generated_charge(1, TRACK_UM)
        * 1e15
        * fraction
    )

    ax.scatter(
        np.arange(len(decay_values)),
        qcrit.ravel() / charge_per_let,
        color="black",
        marker="_",
        s=180,
        label="Critical LET estimate"
    )

    ax.set_ylim(
        LET_VALUES[0],
        LET_VALUES[-1]
    )

    ax.set_xlabel(
        "Decay constant (ps; discrete settings)"
    )

    ax.set_ylabel("LET (MeV cm2/mg)")

    ax.set_title(
        "SEU Conditions: LET vs Pulse Duration"
    )

    ax.legend(
        handles=LEGEND,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
        ncol=3,
        fontsize=8
    )

    fig.text(
        0.5,
        0.025,
        "Centered strike | Diffusion = 50 ps | "
        "Track = 1 um",
        ha="center",
        fontsize=8
    )

    plt.tight_layout(
        rect=[0, 0.09, 1, 1]
    )

    plt.savefig(
        FIGURE_DIR / "map_let_duration.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# ==========================================
# 11. MAP 4: SPATIAL SENSITIVITY
# ==========================================

def map_spatial(thresholds):

    lower, upper, qcrit = get_threshold(
        thresholds,
        REFERENCE_DECAY_PS
    )

    X, Y = np.meshgrid(
        SPATIAL_VALUES,
        SPATIAL_VALUES
    )

    # Calculate effective charge for each
    # spatial coordinate.

    charge = np.array([
        effective_charge_fc(
            REFERENCE_LET,
            x,
            y,
            REFERENCE_DIFFUSION_PS
        )
        for x, y in zip(
            X.ravel(),
            Y.ravel()
        )
    ]).reshape(X.shape)

    states = save_map_data(
        "map_spatial.csv",
        "x_um",
        "y_um",
        X,
        Y,
        charge,
        lower,
        upper,
        qcrit
    )

    plot_map(
        X,
        Y,
        states,
        charge / qcrit,
        "X position (um)",
        "Y position (um)",
        "Spatial SEU Conditions",
        "map_spatial.png",
        "LET = 10 | Diffusion = 50 ps | TF = 100 ps",
        spatial=True
    )


# ==========================================
# 12. FIGURE 5: CRITICAL LET BOUNDARIES
# ==========================================

def critical_let_boundaries(thresholds):

    records = []

    fig, ax = plt.subplots(
        figsize=(10, 7)
    )

    fractions = np.array([
        collection_fraction(
            x,
            0,
            REFERENCE_DIFFUSION_PS
        )
        for x in DISTANCE_VALUES
    ])

    charge_per_let = (
        generated_charge(1, TRACK_UM)
        * 1e15
        * fractions
    )

    for _, row in thresholds.iterrows():

        lower = row["lower_fc"]
        upper = row["upper_fc"]
        qcrit = row["qcrit_fc"]

        decay = row["decay_ps"]

        valid = charge_per_let > 0

        let_crit = np.full(
            charge_per_let.shape,
            np.inf
        )

        let_lower = let_crit.copy()
        let_upper = let_crit.copy()

        np.divide(
            qcrit,
            charge_per_let,
            out=let_crit,
            where=valid
        )

        np.divide(
            lower,
            charge_per_let,
            out=let_lower,
            where=valid
        )

        np.divide(
            upper,
            charge_per_let,
            out=let_upper,
            where=valid
        )

        line, = ax.plot(
            DISTANCE_VALUES,
            let_crit,
            label=f"TF = {decay:g} ps"
        )

        ax.fill_between(
            DISTANCE_VALUES,
            let_lower,
            let_upper,
            where=valid,
            color=line.get_color(),
            alpha=0.12
        )

        for i, x in enumerate(
            DISTANCE_VALUES
        ):

            records.append({
                "x_position_um": x,
                "decay_ps": decay,
                "critical_let": let_crit[i],
                "lower_let": let_lower[i],
                "upper_let": let_upper[i]
            })

    ax.set_xlabel("Strike X position (um)")

    ax.set_ylabel(
        "Model-derived critical LET (MeV cm2/mg)"
    )

    ax.set_title(
        "Critical LET Boundaries for Different "
        "Current Pulse Durations"
    )

    ax.set_ylim(0, 100)
    ax.set_xlim(0, 2)

    ax.grid(alpha=0.3)
    ax.legend()

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "critical_let_boundaries.png",
        dpi=300
    )

    plt.close()

    pd.DataFrame(records).to_csv(
        DATA_DIR / "critical_let_boundaries.csv",
        index=False
    )


# ==========================================
# 13. MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    thresholds = load_qcrit_data()

    print("\nCRITICAL CHARGE INPUT DATA")
    print("=" * 50)

    print(
        thresholds[[
            "decay_ps",
            "lower_fc",
            "upper_fc",
            "qcrit_fc"
        ]].to_string(index=False)
    )

    print("\nGenerating Map 1...")
    map_let_position(thresholds)

    print("\nGenerating Map 2...")
    map_let_diffusion(thresholds)

    print("\nGenerating Map 3...")
    map_let_duration(thresholds)

    print("\nGenerating Map 4...")
    map_spatial(thresholds)

    print("\nGenerating critical LET boundaries...")
    critical_let_boundaries(thresholds)

    print("\n" + "=" * 50)
    print("ALL SEU CONDITION MAPS GENERATED")
    print("=" * 50)

    print(f"Data: {DATA_DIR}")
    print(f"Figures: {FIGURE_DIR}")
