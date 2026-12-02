
import subprocess
import tempfile
import shutil
import re

from pathlib import Path

import numpy as np


# Project paths
ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "circuit" / "sram_seu.cir"


def simulate_sram(
    charge_fc,
    rise_ps=10,
    decay_ps=100
):
    """
    Execute one SRAM radiation simulation.

    Parameters:
        charge_fc: Injected charge in fC
        rise_ps: Rise-related time constant in ps
        decay_ps: Decay time constant in ps

    Returns:
        Dictionary containing simulation results.
    """

    # 1. Validate input parameters
    if not np.all(np.isfinite(
        [charge_fc, rise_ps, decay_ps]
    )):
        raise ValueError("Parameters must be finite")

    if charge_fc < 0:
        raise ValueError("Charge must be non-negative")

    if rise_ps <= 0 or decay_ps <= rise_ps:
        raise ValueError("Require 0 < TR < TF")

    # 2. Locate ngspice
    executable = shutil.which("ngspice_con")

    if executable is None:
        raise RuntimeError(
            "ngspice_con was not found in PATH"
        )

    # 3. Read the original netlist
    netlist = TEMPLATE.read_text(encoding="utf-8")

    # 4. Replace radiation parameters
    parameters = {
        "QINJ": f"{charge_fc:.12g}f",
        "TR": f"{rise_ps:.12g}p",
        "TF": f"{decay_ps:.12g}p",
        "T0": "1n"
    }

    for name, value in parameters.items():

        netlist, count = re.subn(
            rf"(?im)^\.param\s+{name}\s*=.*$",
            f".param {name}={value}",
            netlist
        )

        if count != 1:
            raise RuntimeError(
                f"Expected one parameter: {name}"
            )

    # 5. Set the initial memory state
    netlist, count = re.subn(
        r"(?im)^\.ic\s+.*$",
        ".ic V(q)=1 V(qb)=0",
        netlist
    )

    if count != 1:
        raise RuntimeError("Missing initial conditions")

    # 6. Adapt the simulation duration
    stop_ns = max(
        5.0,
        1.0 + 20 * decay_ps / 1000 + 1.0
    )

    max_step_ps = min(1.0, rise_ps / 10)

    netlist, count = re.subn(
        r"(?im)^\.tran\s+.*$",
        f".tran {max_step_ps}p {stop_ns}n "
        f"0 {max_step_ps}p UIC",
        netlist
    )

    if count != 1:
        raise RuntimeError("Missing transient command")

    # 7. Redirect the simulation output
    netlist, count = re.subn(
        r"(?im)^wrdata\s+.*$",
        "wrdata waveform.dat v(q) v(qb) i(VSENSE)",
        netlist
    )

    if count != 1:
        raise RuntimeError("Missing wrdata command")

    # 8. Create a temporary simulation directory
    with tempfile.TemporaryDirectory() as folder:

        workdir = Path(folder)

        circuit_file = workdir / "simulation.cir"
        output_file = workdir / "waveform.dat"

        circuit_file.write_text(
            netlist,
            encoding="utf-8"
        )

        # 9. Execute ngspice automatically
        process = subprocess.run(
            [executable, "-b", str(circuit_file)],
            cwd=workdir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60
        )

        # 10. Check whether simulation succeeded
        if (
            process.returncode != 0
            or not output_file.exists()
        ):
            raise RuntimeError(
                "ngspice simulation failed:\n"
                + process.stdout
                + "\n"
                + process.stderr
            )

        # 11. Load numerical results
        data = np.loadtxt(
            output_file,
            skiprows=1
        )

    # 12. Validate the exported waveform
    if (
        data.ndim != 2
        or data.shape[1] != 4
        or len(data) < 2
        or not np.all(np.isfinite(data))
    ):
        raise RuntimeError("Invalid simulation data")

    time_s = data[:, 0]
    q = data[:, 1]
    qb = data[:, 2]
    current = data[:, 3]

    if np.any(np.diff(time_s) <= 0):
        raise RuntimeError("Invalid time sequence")

    if time_s[-1] < stop_ns * 1e-9 * 0.999:
        raise RuntimeError("Incomplete simulation")

    # 13. Verify the initial state
    before_strike = time_s < 0.9e-9

    if (
        not np.any(before_strike)
        or not np.all(q[before_strike] > 0.8)
        or not np.all(qb[before_strike] < 0.2)
    ):
        raise RuntimeError("Invalid initial SRAM state")

    # 14. Verify the injected charge
    measured_charge_fc = (
        np.trapezoid(current, time_s) * 1e15
    )

    if not np.isclose(
        measured_charge_fc,
        charge_fc,
        rtol=0.01,
        atol=0.001
    ):
        raise RuntimeError(
            "Injected charge verification failed"
        )

    # 15. Analyze the final 0.5 ns
    final_window = (
        time_s >= time_s[-1] - 0.5e-9
    )

    if (
        np.all(q[final_window] < 0.2)
        and np.all(qb[final_window] > 0.8)
    ):
        outcome = "SEU"

    elif (
        np.all(q[final_window] > 0.8)
        and np.all(qb[final_window] < 0.2)
    ):
        outcome = "Recovery"

    else:
        outcome = "Unresolved"

    # 16. Return simulation results
    return {
        "charge_fc": charge_fc,
        "rise_ps": rise_ps,
        "decay_ps": decay_ps,
        "measured_charge_fc": measured_charge_fc,
        "peak_current_ua": np.max(current) * 1e6,
        "minimum_q_v": np.min(q),
        "final_q_v": q[-1],
        "final_qb_v": qb[-1],
        "outcome": outcome,
        "time_s": time_s,
        "q": q,
        "qb": qb,
        "current_a": current
    }


# Independent simulator test
if __name__ == "__main__":

    result = simulate_sram(10)

    print("AUTOMATED SRAM SIMULATION")
    print("-------------------------")

    print(f"Charge: {result['charge_fc']} fC")

    print(
        f"Measured charge: "
        f"{result['measured_charge_fc']:.4f} fC"
    )

    print(
        f"Peak current: "
        f"{result['peak_current_ua']:.4f} uA"
    )

    print(f"Final Q: {result['final_q_v']:.6f} V")
    print(f"Final QB: {result['final_qb_v']:.6f} V")

    print(f"Outcome: {result['outcome']}")
