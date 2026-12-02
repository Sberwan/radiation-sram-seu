
import numpy as np
import matplotlib.pyplot as plt

# Load ngspice results
data = np.loadtxt(
    "results/data/sram_seu.dat",
    skiprows=1
)

# Extract simulation variables
time_s = data[:, 0]
q = data[:, 1]
qb = data[:, 2]
current_a = data[:, 3]

# Convert units
time_ns = time_s * 1e9
current_ua = current_a * 1e6

# Calculate total injected charge numerically
injected_charge = np.trapezoid(
    current_a, time_s
)

injected_charge_fc = injected_charge * 1e15

# Identify peak current
peak_index = np.argmax(current_a)
peak_current = current_ua[peak_index]

# Create two aligned scientific plots
fig, (ax1, ax2) = plt.subplots(
    2, 1,
    figsize=(10, 8),
    sharex=True
)

# Plot 1: Radiation-induced current
ax1.plot(
    time_ns, current_ua,
    color="purple",
    linewidth=2
)

ax1.set_ylabel("Current (µA)")
ax1.set_title("Radiation-Induced Current Pulse")
ax1.axvline(1, color="gray", linestyle="--")
ax1.grid(alpha=0.3)

# Plot 2: SRAM voltage response
ax2.plot(time_ns, q, label="Q", linewidth=2)
ax2.plot(time_ns, qb, label="QB", linewidth=2)

ax2.axvline(
    1,
    color="gray",
    linestyle="--",
    label="Ion strike"
)

ax2.set_xlabel("Time (ns)")
ax2.set_ylabel("Voltage (V)")
ax2.set_title("6T SRAM Response")
ax2.legend()
ax2.grid(alpha=0.3)

plt.tight_layout()

plt.savefig(
    "results/figures/sram_seu.png",
    dpi=300
)

# Analyze the final 0.5 ns
final_window = time_ns >= time_ns[-1] - 0.5

if (
    np.all(q[final_window] < 0.2)
    and np.all(qb[final_window] > 0.8)
):
    outcome = "SINGLE EVENT UPSET"

elif (
    np.all(q[final_window] > 0.8)
    and np.all(qb[final_window] < 0.2)
):
    outcome = "RECOVERY - NO UPSET"

else:
    outcome = "UNRESOLVED STATE"

# Display numerical results
print("SRAM RADIATION SIMULATION")
print("-------------------------")

print(f"Injected charge: {injected_charge_fc:.4f} fC")
print(f"Peak current: {peak_current:.4f} µA")
print(f"Minimum Q voltage: {np.min(q):.4f} V")
print(f"Final Q: {q[-1]:.6f} V")
print(f"Final QB: {qb[-1]:.6f} V")

print("-------------------------")
print(f"RESULT: {outcome}")

plt.show()
