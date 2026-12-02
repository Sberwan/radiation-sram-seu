import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

from radiation.energy_deposition import generated_charge

# Experimental parameters
track_um = 1.0
let_values = np.linspace(0, 100, 101)

# Calculate generated charge in femtocoulombs
charge_values = [
    generated_charge(let, track_um) * 1e15
    for let in let_values
]

# Save numerical results
data = pd.DataFrame({
    "LET_MeV_cm2_mg": let_values,
    "Generated_charge_fC": charge_values
})

data.to_csv("results/data/let_sweep.csv", index=False)

# Generate scientific plot
plt.figure(figsize=(8, 5))

plt.plot(let_values, charge_values, linewidth=2)

plt.xlabel("LET (MeV cm²/mg)")
plt.ylabel("Generated charge (fC)")
plt.title("Effect of LET on Radiation-Induced Charge Generation")

plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig("results/figures/let_sweep.png", dpi=300)

plt.show()
