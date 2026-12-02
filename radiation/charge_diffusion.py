import numpy as np
import matplotlib.pyplot as plt

from scipy.special import erf
from radiation.energy_deposition import generated_charge


# Model parameters
DIFFUSION_COEFFICIENT = 0.001  # µm²/ps
INITIAL_SIGMA = 0.05          # µm

# Sensitive region boundaries (µm)
X_MIN = -0.2
X_MAX = 0.2

Y_MIN = -0.2
Y_MAX = 0.2

def diffusion_sigma(time_ps):
    """
    Calculate the Gaussian charge cloud width
    after a given diffusion time.
    """

    if time_ps < 0:
        raise ValueError("Time must be non-negative")

    sigma = np.sqrt(
        INITIAL_SIGMA**2
        + 2 * DIFFUSION_COEFFICIENT * time_ps
    )

    return sigma

def charge_density(x, y, x0, y0, time_ps, q_gen):
    """
    Calculate the spatial charge density
    in C/µm².
    """

    sigma = diffusion_sigma(time_ps)

    distance_squared = (
        (x - x0)**2 + (y - y0)**2
    )

    normalization = q_gen / (
        2 * np.pi * sigma**2
    )

    density = normalization * np.exp(
        -distance_squared / (2 * sigma**2)
    )

    return density

def gaussian_fraction(lower, upper, center, sigma):
    """
    Calculate the fraction of a normalized
    1D Gaussian inside an interval.
    """

    upper_term = erf(
        (upper - center) / (np.sqrt(2) * sigma)
    )

    lower_term = erf(
        (lower - center) / (np.sqrt(2) * sigma)
    )

    return 0.5 * (upper_term - lower_term)

def collection_fraction(x0, y0, time_ps):
    """
    Estimate the charge fraction overlapping
    the rectangular sensitive region.
    """

    sigma = diffusion_sigma(time_ps)

    fraction_x = gaussian_fraction(
        X_MIN, X_MAX, x0, sigma
    )

    fraction_y = gaussian_fraction(
        Y_MIN, Y_MAX, y0, sigma
    )

    eta = fraction_x * fraction_y

    return eta

def collected_charge(let, track_um, x0, y0, time_ps):
    """
    Estimate collected charge in coulombs
    using the Gaussian overlap approximation.
    """

    q_gen = generated_charge(let, track_um)

    eta = collection_fraction(x0, y0, time_ps)

    q_col = q_gen * eta

    return q_col

if __name__ == "__main__":

    let = 10
    track_um = 1.0

    x0 = 0.0
    y0 = 0.0

    time_ps = 50

    q_gen = generated_charge(let, track_um)

    sigma = diffusion_sigma(time_ps)

    eta = collection_fraction(x0, y0, time_ps)

    q_col = collected_charge(
        let, track_um, x0, y0, time_ps
    )

    print("RADIATION CHARGE COLLECTION")
    print("---------------------------")

    print(f"LET: {let} MeV cm²/mg")
    print(f"Ion impact: ({x0}, {y0}) µm")
    print(f"Diffusion time: {time_ps} ps")

    print(f"Gaussian width: {sigma:.4f} µm")
    print(f"Generated charge: {q_gen * 1e15:.4f} fC")
    print(f"Collection fraction: {eta * 100:.2f}%")
    print(f"Collected charge: {q_col * 1e15:.4f} fC")

    # Create a 2D spatial grid
    x = np.linspace(-1.5, 1.5, 300)
    y = np.linspace(-1.5, 1.5, 300)

    X, Y = np.meshgrid(x, y)

    # Calculate charge density across the grid
    density = charge_density(
        X, Y, x0, y0, time_ps, q_gen
    )

    # Convert density to fC/µm²
    density_fc = density * 1e15

    # Create visualization
    fig, ax = plt.subplots(figsize=(7, 6))

    image = ax.imshow(
        density_fc,
        extent=[-1.5, 1.5, -1.5, 1.5],
        origin="lower",
        cmap="viridis"
    )

    # Draw the sensitive region
    rectangle = plt.Rectangle(
        (X_MIN, Y_MIN),
        X_MAX - X_MIN,
        Y_MAX - Y_MIN,
        edgecolor="white",
        facecolor="none",
        linewidth=2,
        linestyle="--",
        label="Sensitive region"
    )

    ax.add_patch(rectangle)

    # Mark the ion impact position
    ax.scatter(
        x0, y0,
        color="red",
        marker="x",
        label="Ion impact"
    )

    fig.colorbar(
        image,
        ax=ax,
        label="Charge density (fC/µm²)"
    )

    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    ax.set_title(f"Charge Diffusion at {time_ps} ps")

    ax.legend()
    plt.tight_layout()

    plt.savefig(
        "results/figures/charge_diffusion.png",
        dpi=300
    )

    plt.show()

