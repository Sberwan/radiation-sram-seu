
import numpy as np
import matplotlib.pyplot as plt

# Load ngspice simulation results
data = np.loadtxt(
    "results/data/sram_baseline.dat",
    skiprows=1
)

# Extract columns
time_s = data[:, 0]
q = data[:, 1]
qb = data[:, 2]

# Convert seconds to nanoseconds
time_ns = time_s * 1e9

# Create the voltage plot
plt.figure(figsize=(9, 5))

plt.plot(time_ns, q, label="Q", linewidth=2)
plt.plot(time_ns, qb, label="QB", linewidth=2)

plt.xlabel("Time (ns)")
plt.ylabel("Voltage (V)")
plt.title("6T SRAM Cell - Baseline Hold Mode")

plt.ylim(-0.1, 1.1)
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

# Save the figure
plt.savefig(
    "results/figures/sram_baseline.png",
    dpi=300
)

# Display final storage state
print("SRAM BASELINE SIMULATION")
print("------------------------")
print(f"Final Q: {q[-1]:.6f} V")
print(f"Final QB: {qb[-1]:.6f} V")

# Verify the stored state throughout the simulation
if np.all(q > 0.8) and np.all(qb < 0.2):
    print("PASS: SRAM retained its initial state.")
else:
    print("WARNING: Unexpected storage-node behavior.")

plt.show()
