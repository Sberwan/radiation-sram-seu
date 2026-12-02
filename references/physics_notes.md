What happens when an energetic ion passes through silicon?
    It creates electron-holes pairs proportional to its Linear Engery Transfer

What is the difference between deposited energy and generated charge?
    Deposited energy is the amount of energy transferred to the material, while generated energy is 
    the ammount of energy used to generate electron-hole pairs

Why is collected charge different from generated charge?
    Because not all collected charge become generated charge.

How does diffusion influence charge collection?
    By increasing the area in which the silicon substrate can collect charge

Why does the duration of a current pulse matter for an SRAM upset?
    Because a shorter current pulse has a higher intensity, meaning higher chance to overcome
    the critical charge and cause the SEU.


### Energy Deposition Model

The initial energy deposition model assumes an ion traveling through homogeneous silicon along a straight trajectory with constant mass Linear Energy Transfer (LET).

The deposited energy is calculated using the material density and ion track length. Electron-hole pair generation is estimated using an average pair creation energy of 3.6 eV in silicon.

The generated charge is calculated from the estimated carrier population and the elementary charge.

This analytical model does not account for variations in stopping power along the ion trajectory, energy-loss fluctuations, recombination, or electric-field-driven charge transport. The generated charge therefore represents an initial charge-generation estimate rather than the actual charge collected at a transistor node.




### Physical Model Verification

The physical model was verified using analytical consistency checks and numerical integration.

Automated tests evaluated zero-LET behavior, LET proportionality, ion track length proportionality, Gaussian spreading, charge bounds, spatial symmetry, and numerical charge conservation.

The LET sweep demonstrated the expected linear relationship between mass LET and generated charge under a constant ion track length assumption.

These tests establish internal mathematical and computational consistency. They do not constitute experimental validation against measured semiconductor radiation responses or technology-specific TCAD simulations.