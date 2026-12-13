## Unplug USB while running from it (cable pulled at 1 ms), load 35 mA at 3.3 V
| Cell | Q3 gate | LDO dropout | min VSYS | min +3V3 | +3V3 < 3.135 V for | +3V3 < 2.7 V for |
|---|---|---|---|---|---|---|
| 3.5 V | first draft (gate on VIN, 100k) | typ | 2.90 V | 2.80 V | 77.8 ms | 0.0 ms |
| 3.5 V | first draft (gate on VIN, 100k) | worst | 2.89 V | 2.31 V | 398.9 ms | 78.4 ms |
| 3.5 V | gate on VIN, 10k | typ | 2.90 V | 2.80 V | 18.1 ms | 0.0 ms |
| 3.5 V | gate on VIN, 10k | worst | 2.89 V | 2.31 V | 398.9 ms | 18.3 ms |
| 3.5 V | gate on VIN, 1k | typ | 2.90 V | 2.80 V | 2.6 ms | 0.0 ms |
| 3.5 V | gate on VIN, 1k | worst | 2.89 V | 2.31 V | 398.9 ms | 2.5 ms |
| 3.5 V | as built (gate from VBUS via B5819W, 10k) | typ | 3.49 V | 3.30 V | 0.0 ms | 0.0 ms |
| 3.5 V | as built (gate from VBUS via B5819W, 10k) | worst | 3.49 V | 3.05 V | 398.8 ms | 0.0 ms |
| 3.7 V | first draft (gate on VIN, 100k) | typ | 3.10 V | 3.01 V | 71.5 ms | 0.0 ms |
| 3.7 V | first draft (gate on VIN, 100k) | worst | 3.10 V | 2.57 V | 73.5 ms | 71.7 ms |
| 3.7 V | gate on VIN, 10k | typ | 3.10 V | 3.01 V | 16.4 ms | 0.0 ms |
| 3.7 V | gate on VIN, 10k | worst | 3.10 V | 2.57 V | 17.5 ms | 16.4 ms |
| 3.7 V | gate on VIN, 1k | typ | 3.10 V | 3.01 V | 2.2 ms | 0.0 ms |
| 3.7 V | gate on VIN, 1k | worst | 3.10 V | 2.57 V | 2.7 ms | 1.9 ms |
| 3.7 V | as built (gate from VBUS via B5819W, 10k) | typ | 3.69 V | 3.30 V | 0.0 ms | 0.0 ms |
| 3.7 V | as built (gate from VBUS via B5819W, 10k) | worst | 3.69 V | 3.28 V | 0.0 ms | 0.0 ms |
| 4.0 V | first draft (gate on VIN, 100k) | typ | 3.41 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | first draft (gate on VIN, 100k) | worst | 3.40 V | 2.94 V | 65.7 ms | 0.0 ms |
| 4.0 V | gate on VIN, 10k | typ | 3.41 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | gate on VIN, 10k | worst | 3.40 V | 2.94 V | 15.2 ms | 0.0 ms |
| 4.0 V | gate on VIN, 1k | typ | 3.41 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | gate on VIN, 1k | worst | 3.40 V | 2.94 V | 2.0 ms | 0.0 ms |
| 4.0 V | as built (gate from VBUS via B5819W, 10k) | typ | 3.99 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | as built (gate from VBUS via B5819W, 10k) | worst | 3.99 V | 3.30 V | 0.0 ms | 0.0 ms |

## Plug USB in (5.0 V, 0.15 ohm cable) at 1 ms
| Case | Q3 gate | peak VBUS current | peak VIN | peak VSYS (LDO input, 6 V max) | +3V3 at 20 ms |
|---|---|---|---|---|---|
| cell at 3.7 V | first draft (gate on VIN, 100k) | 8.3 A | 5.28 V | 5.01 V | 3.30 V |
| cell at 3.7 V | as built (gate from VBUS via B5819W, 10k) | 8.2 A | 5.28 V | 5.00 V | 3.30 V |
| no cell | first draft (gate on VIN, 100k) | 14.0 A | 5.73 V | 5.39 V | 3.30 V |
| no cell | as built (gate from VBUS via B5819W, 10k) | 14.0 A | 5.73 V | 5.39 V | 3.30 V |

## On the cell, no USB: D4 reverse leakage into VIN (steady state after 2 s)
| D4 leakage | Q3 gate | VIN | +3V3 |
|---|---|---|---|
| 4 uA (25 C) | first draft (gate on VIN, 100k) | 0.14 V | 3.30 V |
| 4 uA (25 C) | gate on VIN, 10k | 0.03 V | 3.30 V |
| 4 uA (25 C) | as built (gate from VBUS via B5819W, 10k) | 0.06 V | 3.30 V |
| 60 uA (75 C) | first draft (gate on VIN, 100k) | 2.09 V | 3.30 V |
| 60 uA (75 C) | gate on VIN, 10k | 0.51 V | 3.30 V |
| 60 uA (75 C) | as built (gate from VBUS via B5819W, 10k) | 0.36 V | 3.30 V |

## On USB and charging: current from the cell through Q3 into VSYS (should be ~0)
| VBUS | Cell | Q3 gate | Q3 current | VSYS |
|---|---|---|---|---|
| 4.75 V | 3.7 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.04 V |
| 4.75 V | 3.7 V | as built (gate from VBUS via B5819W, 10k) | -0.0 uA | 4.04 V |
| 4.75 V | 4.15 V | first draft (gate on VIN, 100k) | 0.0 uA | 4.09 V |
| 4.75 V | 4.15 V | as built (gate from VBUS via B5819W, 10k) | 0.0 uA | 4.09 V |
| 5.0 V | 3.7 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.29 V |
| 5.0 V | 3.7 V | as built (gate from VBUS via B5819W, 10k) | -0.0 uA | 4.29 V |
| 5.0 V | 4.15 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.34 V |
| 5.0 V | 4.15 V | as built (gate from VBUS via B5819W, 10k) | -0.0 uA | 4.34 V |
| 5.25 V | 3.7 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.54 V |
| 5.25 V | 3.7 V | as built (gate from VBUS via B5819W, 10k) | -0.0 uA | 4.54 V |
| 5.25 V | 4.15 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.59 V |
| 5.25 V | 4.15 V | as built (gate from VBUS via B5819W, 10k) | -0.0 uA | 4.59 V |
