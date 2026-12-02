
import numpy as np

from radiation.energy_deposition import (
    deposited_energy,
    generated_charge
)

from radiation.charge_diffusion import (
    diffusion_sigma,
    collection_fraction,
    collected_charge,
    charge_density
)


print("PHYSICAL MODEL VERIFICATION")
print("---------------------------")


# TEST 1: Zero LET
assert generated_charge(0, 1) == 0
print("PASS: Zero LET")


# TEST 2: LET proportionality
q1 = generated_charge(10, 1)
q2 = generated_charge(20, 1)

assert np.isclose(q2 / q1, 2)
print("PASS: LET proportionality")


# TEST 3: Track length proportionality
q3 = generated_charge(10, 2)

assert np.isclose(q3 / q1, 2)
print("PASS: Track length proportionality")


# TEST 4: Gaussian spreading
sigma_1 = diffusion_sigma(10)
sigma_2 = diffusion_sigma(100)

assert sigma_2 > sigma_1
print("PASS: Gaussian spreading")


# TEST 5: Charge bounds
for x0 in np.linspace(-2, 2, 41):
    for time_ps in [0, 10, 50, 100, 200]:

        eta = collection_fraction(x0, 0, time_ps)

        q_col = collected_charge(
            10, 1, x0, 0, time_ps
        )

        assert 0 <= eta <= 1
        assert 0 <= q_col <= q1

print("PASS: Charge bounds")


# TEST 6: Spatial symmetry
eta_left = collection_fraction(-0.5, 0, 50)
eta_right = collection_fraction(0.5, 0, 50)

assert np.isclose(eta_left, eta_right)
print("PASS: Spatial symmetry")


print("---------------------------")
print("ALL PHYSICAL MODEL TESTS PASSED")


# TEST 7: Numerical charge conservation

x = np.linspace(-5, 5, 501)
y = np.linspace(-5, 5, 501)

X, Y = np.meshgrid(x, y)

density = charge_density(
    X, Y, 0, 0, 50, q1
)

integral_x = np.trapezoid(
    density, x, axis=1
)

total_charge = np.trapezoid(
    integral_x, y
)

relative_error = abs(
    total_charge - q1
) / q1

print(f"Original charge: {q1 * 1e15:.6f} fC")
print(f"Integrated charge: {total_charge * 1e15:.6f} fC")
print(f"Relative error: {relative_error:.6e}")

assert relative_error < 0.001

print("PASS: Numerical charge conservation")