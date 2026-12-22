## Unplug USB while running from it (cable pulled at 1 ms), load 35 mA at 3.3 V
| Cell | Q3 gate | LDO dropout | min VSYS | min +3V3 | +3V3 < 3.135 V for | +3V3 < 2.7 V for |
|---|---|---|---|---|---|---|
| 3.5 V | first draft (gate on VIN, 100k) | typ | 2.90 V | 2.80 V | 77.8 ms | 0.0 ms |
| 3.5 V | first draft (gate on VIN, 100k) | worst | 2.89 V | 2.31 V | 398.9 ms | 78.4 ms |
| 3.5 V | gate on VIN, 10k | typ | 2.90 V | 2.80 V | 18.1 ms | 0.0 ms |
| 3.5 V | gate on VIN, 10k | worst | 2.89 V | 2.31 V | 398.9 ms | 18.3 ms |
| 3.5 V | gate on VIN, 1k | typ | 2.90 V | 2.80 V | 2.6 ms | 0.0 ms |
| 3.5 V | gate on VIN, 1k | worst | 2.89 V | 2.31 V | 398.9 ms | 2.5 ms |
| 3.5 V | gate from VBUS via B5819W, 10k | typ | 3.49 V | 3.30 V | 0.0 ms | 0.0 ms |
| 3.5 V | gate from VBUS via B5819W, 10k | worst | 3.49 V | 3.05 V | 398.8 ms | 0.0 ms |
| 3.5 V | as built (+ D8 across Q3) | typ | 3.49 V | 3.30 V | 0.0 ms | 0.0 ms |
| 3.5 V | as built (+ D8 across Q3) | worst | 3.49 V | 3.05 V | 398.8 ms | 0.0 ms |
| 3.7 V | first draft (gate on VIN, 100k) | typ | 3.10 V | 3.01 V | 71.5 ms | 0.0 ms |
| 3.7 V | first draft (gate on VIN, 100k) | worst | 3.10 V | 2.57 V | 73.5 ms | 71.7 ms |
| 3.7 V | gate on VIN, 10k | typ | 3.10 V | 3.01 V | 16.4 ms | 0.0 ms |
| 3.7 V | gate on VIN, 10k | worst | 3.10 V | 2.57 V | 17.5 ms | 16.4 ms |
| 3.7 V | gate on VIN, 1k | typ | 3.10 V | 3.01 V | 2.2 ms | 0.0 ms |
| 3.7 V | gate on VIN, 1k | worst | 3.10 V | 2.57 V | 2.7 ms | 1.9 ms |
| 3.7 V | gate from VBUS via B5819W, 10k | typ | 3.69 V | 3.30 V | 0.0 ms | 0.0 ms |
| 3.7 V | gate from VBUS via B5819W, 10k | worst | 3.69 V | 3.28 V | 0.0 ms | 0.0 ms |
| 3.7 V | as built (+ D8 across Q3) | typ | 3.69 V | 3.30 V | 0.0 ms | 0.0 ms |
| 3.7 V | as built (+ D8 across Q3) | worst | 3.69 V | 3.28 V | 0.0 ms | 0.0 ms |
| 4.0 V | first draft (gate on VIN, 100k) | typ | 3.41 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | first draft (gate on VIN, 100k) | worst | 3.40 V | 2.94 V | 65.7 ms | 0.0 ms |
| 4.0 V | gate on VIN, 10k | typ | 3.41 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | gate on VIN, 10k | worst | 3.40 V | 2.94 V | 15.2 ms | 0.0 ms |
| 4.0 V | gate on VIN, 1k | typ | 3.41 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | gate on VIN, 1k | worst | 3.40 V | 2.94 V | 2.0 ms | 0.0 ms |
| 4.0 V | gate from VBUS via B5819W, 10k | typ | 3.99 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | gate from VBUS via B5819W, 10k | worst | 3.99 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | as built (+ D8 across Q3) | typ | 3.99 V | 3.30 V | 0.0 ms | 0.0 ms |
| 4.0 V | as built (+ D8 across Q3) | worst | 3.99 V | 3.30 V | 0.0 ms | 0.0 ms |

## VBUS decays slowly (PC or charger loses mains, cable still in), load 35 mA at 3.3 V
| VBUS fall | Cell | D8 | LDO dropout | min +3V3 | +3V3 < 3.135 V for |
|---|---|---|---|---|---|
| 20ms | 3.5 V | none | typ | 2.80 V | 5 ms |
| 20ms | 3.5 V | none | worst | 2.31 V | 296 ms |
| 20ms | 3.5 V | fitted | typ | 3.14 V | 0 ms |
| 20ms | 3.5 V | fitted | worst | 2.73 V | 296 ms |
| 20ms | 3.7 V | none | typ | 3.01 V | 4 ms |
| 20ms | 3.7 V | none | worst | 2.57 V | 6 ms |
| 20ms | 3.7 V | fitted | typ | 3.30 V | 0 ms |
| 20ms | 3.7 V | fitted | worst | 2.97 V | 6 ms |
| 20ms | 3.9 V | none | typ | 3.22 V | 0 ms |
| 20ms | 3.9 V | none | worst | 2.82 V | 4 ms |
| 20ms | 3.9 V | fitted | typ | 3.30 V | 0 ms |
| 20ms | 3.9 V | fitted | worst | 3.21 V | 0 ms |
| 200ms | 3.5 V | none | typ | 2.80 V | 47 ms |
| 200ms | 3.5 V | none | worst | 2.31 V | 270 ms |
| 200ms | 3.5 V | fitted | typ | 3.13 V | 18 ms |
| 200ms | 3.5 V | fitted | worst | 2.73 V | 270 ms |
| 200ms | 3.7 V | none | typ | 3.01 V | 38 ms |
| 200ms | 3.7 V | none | worst | 2.57 V | 57 ms |
| 200ms | 3.7 V | fitted | typ | 3.30 V | 0 ms |
| 200ms | 3.7 V | fitted | worst | 2.97 V | 56 ms |
| 200ms | 3.9 V | none | typ | 3.22 V | 0 ms |
| 200ms | 3.9 V | none | worst | 2.82 V | 44 ms |
| 200ms | 3.9 V | fitted | typ | 3.30 V | 0 ms |
| 200ms | 3.9 V | fitted | worst | 3.21 V | 0 ms |

## Plug USB in (5.0 V, 0.15 ohm cable) at 1 ms
| Case | Q3 gate | peak VBUS current | peak VIN | peak VSYS (LDO input, 6 V max) | +3V3 at 20 ms |
|---|---|---|---|---|---|
| cell at 3.7 V | first draft (gate on VIN, 100k) | 8.3 A | 5.28 V | 5.01 V | 3.30 V |
| cell at 3.7 V | as built (+ D8 across Q3) | 8.2 A | 5.27 V | 4.99 V | 3.30 V |
| no cell | first draft (gate on VIN, 100k) | 14.0 A | 5.73 V | 5.39 V | 3.30 V |
| no cell | as built (+ D8 across Q3) | 13.9 A | 5.71 V | 5.37 V | 3.30 V |

## On the cell, no USB: D4 reverse leakage into VIN (steady state after 2 s)
| D4 leakage | Q3 gate | VIN | +3V3 |
|---|---|---|---|
| 4 uA (25 C) | first draft (gate on VIN, 100k) | 0.14 V | 3.30 V |
| 4 uA (25 C) | gate on VIN, 10k | 0.03 V | 3.30 V |
| 4 uA (25 C) | as built (+ D8 across Q3) | 0.06 V | 3.30 V |
| 60 uA (75 C) | first draft (gate on VIN, 100k) | 2.09 V | 3.30 V |
| 60 uA (75 C) | gate on VIN, 10k | 0.51 V | 3.30 V |
| 60 uA (75 C) | as built (+ D8 across Q3) | 0.29 V | 3.30 V |

## On USB and charging: current from the cell through Q3 into VSYS (should be ~0)
| VBUS | Cell | Q3 gate | Q3 current | VSYS |
|---|---|---|---|---|
| 4.75 V | 3.7 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.04 V |
| 4.75 V | 3.7 V | as built (+ D8 across Q3) | -0.0 uA | 4.04 V |
| 4.75 V | 4.15 V | first draft (gate on VIN, 100k) | 0.0 uA | 4.09 V |
| 4.75 V | 4.15 V | as built (+ D8 across Q3) | 0.0 uA | 4.09 V |
| 5.0 V | 3.7 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.29 V |
| 5.0 V | 3.7 V | as built (+ D8 across Q3) | -0.0 uA | 4.29 V |
| 5.0 V | 4.15 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.34 V |
| 5.0 V | 4.15 V | as built (+ D8 across Q3) | -0.0 uA | 4.34 V |
| 5.25 V | 3.7 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.54 V |
| 5.25 V | 3.7 V | as built (+ D8 across Q3) | -0.0 uA | 4.54 V |
| 5.25 V | 4.15 V | first draft (gate on VIN, 100k) | -0.0 uA | 4.59 V |

## Cell current by insertion and protector state (positive = charging a correctly fitted cell)
| Case | Q1 gate | peak | steady | VBAT |
|---|---|---|---|---|
| reversed, USB on, charge FET on | on GND (first design) | 45.0 A | 37 mA | 0.96 V |
| reversed, USB on, charge FET on | Q6 lock-out, Vth 0.65 V | 79 uA | 79 uA | 4.20 V |
| reversed, USB on, charge FET on | Q6 lock-out, Vth 1.45 V | 79 uA | 79 uA | 4.20 V |
| reversed, USB on, charge FET off | on GND (first design) | 8 uA | 8 uA | 4.20 V |
| reversed, USB on, charge FET off | Q6 lock-out, Vth 0.65 V | 8 uA | 8 uA | 4.20 V |
| reversed, USB on, charge FET off | Q6 lock-out, Vth 1.45 V | 8 uA | 8 uA | 4.20 V |
| reversed, no USB, charge FET on | on GND (first design) | 0 uA | 0 uA | -0.00 V |
| reversed, no USB, charge FET on | Q6 lock-out, Vth 0.65 V | 37 uA | 35 uA | -0.19 V |
| reversed, no USB, charge FET on | Q6 lock-out, Vth 1.45 V | 37 uA | 35 uA | -0.19 V |
| right way round, USB on | on GND (first design) | 3.8 A | 367 mA | 3.73 V |
| right way round, USB on | Q6 lock-out, Vth 0.65 V | 3.7 A | 367 mA | 3.73 V |
| right way round, USB on | Q6 lock-out, Vth 1.45 V | 3.7 A | 367 mA | 3.73 V |
| right way round, USB on, 2.4 V, over-discharge tripped | on GND (first design) | 8.1 A | 367 mA | 3.12 V |
| right way round, USB on, 2.4 V, over-discharge tripped | Q6 lock-out, Vth 0.65 V | 7.6 A | 367 mA | 3.12 V |
| right way round, USB on, 2.4 V, over-discharge tripped | Q6 lock-out, Vth 1.45 V | 7.6 A | 367 mA | 3.12 V |
| right way round, USB on, 1.5 V, over-discharge tripped | on GND (first design) | 14.7 A | 37 mA | 2.13 V |
| right way round, USB on, 1.5 V, over-discharge tripped | Q6 lock-out, Vth 0.65 V | 13.7 A | 37 mA | 2.13 V |
| right way round, USB on, 1.5 V, over-discharge tripped | Q6 lock-out, Vth 1.45 V | 13.7 A | 37 mA | 2.13 V |
