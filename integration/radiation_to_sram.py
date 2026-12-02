
import numpy as np

from radiation.energy_deposition import (
    deposited_energy,
    generated_pairs,
    generated_charge
)

from radiation.charge_diffusion import (
    diffusion_sigma,
    collection_fraction,
    collected_charge
)

from circuit.sram_simulator import simulate_sram


def calculate_radiation_charge(
    let,
    track_um=1.0,
    x0=0.0,
    y0=0.0,
    diffusion_time_ps=50.0
):
    """
    Calculate the effective radiation-induced
    charge available for current injection.

    LET: MeV cm^2 / mg
    Track length and position: um
    Diffusion time: ps
    """

    # 1. Validate physical parameters
    parameters = [
        let,
        track_um,
        x0,
        y0,
        diffusion_time_ps
    ]

    if not np.all(np.isfinite(parameters)):
        raise ValueError(
            "All physical parameters must be finite"
        )

    if let < 0:
        raise ValueError("LET must be non-negative")

    if track_um <= 0:
        raise ValueError("Track length must be positive")

    if diffusion_time_ps < 0:
        raise ValueError(
            "Diffusion time must be non-negative"
        )

    # 2. Calculate deposited energy
    energy_mev = deposited_energy(
        let,
        track_um
    )

    # 3. Calculate generated electron-hole pairs
    pairs = generated_pairs(
        let,
        track_um
    )

    # 4. Calculate generated charge in coulombs
    qgen_c = generated_charge(
        let,
        track_um
    )

    # 5. Calculate Gaussian diffusion spread
    sigma_um = diffusion_sigma(
        diffusion_time_ps
    )

    # 6. Calculate sensitive-region overlap
    fraction = collection_fraction(
        x0,
        y0,
        diffusion_time_ps
    )

    # 7. Calculate effective collected charge
    qcol_c = collected_charge(
        let,
        track_um,
        x0,
        y0,
        diffusion_time_ps
    )

    # 8. Verify physical consistency
    if not 0 <= fraction <= 1:
        raise RuntimeError(
            "Invalid collection fraction"
        )

    if not 0 <= qcol_c <= qgen_c:
        raise RuntimeError(
            "Collected charge exceeds generated charge"
        )

    if not np.isclose(
        qcol_c,
        qgen_c * fraction,
        rtol=1e-9,
        atol=0
    ):
        raise RuntimeError(
            "Charge consistency verification failed"
        )

    # 9. Convert coulombs to femtocoulombs
    qgen_fc = qgen_c * 1e15
    qcol_fc = qcol_c * 1e15

    # 10. Return physical simulation results
    return {
        "let": let,
        "track_um": track_um,
        "x0_um": x0,
        "y0_um": y0,
        "diffusion_time_ps": diffusion_time_ps,
        "energy_mev": energy_mev,
        "generated_pairs": pairs,
        "generated_charge_fc": qgen_fc,
        "sigma_um": sigma_um,
        "collection_fraction": fraction,
        "collected_charge_fc": qcol_fc
    }


def simulate_radiation_event(
    let,
    track_um=1.0,
    x0=0.0,
    y0=0.0,
    diffusion_time_ps=50.0,
    rise_ps=10.0,
    decay_ps=100.0
):
    """
    Couple the reduced-order radiation model
    with the transistor-level SRAM simulator.
    """

    # 1. Execute the radiation physics model
    physics = calculate_radiation_charge(
        let=let,
        track_um=track_um,
        x0=x0,
        y0=y0,
        diffusion_time_ps=diffusion_time_ps
    )

    # 2. Extract the effective injected charge
    injected_charge_fc = (
        physics["collected_charge_fc"]
    )

    # 3. Execute the electrical simulation
    electrical = simulate_sram(
        charge_fc=injected_charge_fc,
        rise_ps=rise_ps,
        decay_ps=decay_ps
    )

    # 4. Verify the coupling interface
    if not np.isclose(
        electrical["measured_charge_fc"],
        injected_charge_fc,
        rtol=0.01,
        atol=0.001
    ):
        raise RuntimeError(
            "Physics-to-circuit charge mismatch"
        )

    # 5. Return both models' results
    return {
        "physics": physics,
        "electrical": electrical
    }


def print_event_summary(result):

    physics = result["physics"]
    electrical = result["electrical"]

    print("\nINTEGRATED RADIATION SIMULATION")
    print("=" * 45)

    print("\nRADIATION PHYSICS")

    print(
        f"LET: {physics['let']:.4f} "
        "MeV cm^2/mg"
    )

    print(
        f"Deposited energy: "
        f"{physics['energy_mev']:.4f} MeV"
    )

    print(
        f"Generated pairs: "
        f"{physics['generated_pairs']:.0f}"
    )

    print(
        f"Generated charge: "
        f"{physics['generated_charge_fc']:.4f} fC"
    )

    print(
        f"Diffusion spread: "
        f"{physics['sigma_um']:.4f} um"
    )

    print(
        f"Collection fraction: "
        f"{physics['collection_fraction'] * 100:.4f}%"
    )

    print(
        f"Effective collected charge: "
        f"{physics['collected_charge_fc']:.4f} fC"
    )

    print("\nELECTRICAL RESPONSE")

    print(
        f"Injected charge: "
        f"{electrical['charge_fc']:.4f} fC"
    )

    print(
        f"Measured injected charge: "
        f"{electrical['measured_charge_fc']:.4f} fC"
    )

    print(
        f"Peak current: "
        f"{electrical['peak_current_ua']:.4f} uA"
    )

    print(
        f"Final Q: "
        f"{electrical['final_q_v']:.6f} V"
    )

    print(
        f"Final QB: "
        f"{electrical['final_qb_v']:.6f} V"
    )

    print("\n" + "=" * 45)

    print(f"FINAL OUTCOME: {electrical['outcome']}")

    print("=" * 45)


if __name__ == "__main__":

    result = simulate_radiation_event(
        let=10,
        track_um=1.0,
        x0=0.0,
        y0=0.0,
        diffusion_time_ps=50,
        rise_ps=10,
        decay_ps=100
    )

    print_event_summary(result)
