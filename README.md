English | [Polski](README.pl.md)

# tesla-coil

![On the left the photo of our coil with a glowing tube. On the right a simulation: the voltage grows, a tube comes closer and half of it lights up](docs/assets/banner.webp)

[![CI](https://github.com/hapole0n/tesla-coil/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/tesla-coil/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-000080)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-008080)

In June 2025 four of us at a student club wound a miniature Tesla coil: about 400 turns of copper wire, one 2N2222 transistor and one 22 kOhm resistor. It lit a fluorescent tube that was not connected to anything. [The photo](docs/diary/2025-06-03_tube_glows.jpg) is the only proof of that, I have no measurements from that day.

This repository calculates what happened in that circuit. With a supply of 5 V a simulated coil from the middle of the possible dimensions starts by itself, reaches 90 % of its voltage in 17 us and then swings at 3.2 MHz with 4.4 kV at the top.

**What is known and what is not.** Known: the number of turns, the transistor, the resistor. I have no record of the dimensions, the turns of the primary and the supply voltage. The dimensions are estimated from two photos (diameter 25 to 40 mm, length 110 to 190 mm), 2 to 5 turns of the primary and a supply of 4 to 6 V are assumed. The simulation ran for 150 coils spread over all these ranges. All of them start. Nine of ten land between these values:

| Simulated, 5 to 95 % of the coils | Lowest | Middle | Highest |
|---|---:|---:|---:|
| frequency | 2.6 MHz | 3.2 MHz | 4.2 MHz |
| voltage at the top | 2.6 kV | 4.0 kV | 5.9 kV |
| heat in the transistor | 0.9 W | 1.6 W | 3.3 W |

![Three of us in June 2025 with two coils, the breadboard and fluorescent lamps](docs/diary/2025-06-03_coils_and_lamps.jpg)

Three of the four of us with two coils, the circuit on a breadboard and the lamps. The larger coil on the cardboard tube is not calculated here.

## Why it starts by itself

![Circuit with moving currents and an oscilloscope: the start, then two periods in slow motion](docs/assets/start.webp)

The resistor lets a small current into the base, so the transistor conducts a little. Any disturbance makes the secondary swing. The lower end of the secondary is connected to the base, so its own current switches the transistor, and the transistor pushes the primary at the right moment.

The table shows how fast a small disturbance grows when the circuit is linearised around its resting point:

| Circuit | Growth per us | Result of the full simulation |
|---|---:|---|
| as built | 5.0 | 4.4 kV |
| 220 kOhm in place of 22 kOhm | 3.5 | 4.4 kV |
| primary connected the other way round | -3.8 | dies out |
| no resistor | -0.03 | dies out |

So the value of the resistor hardly matters, but without it nothing happens. If such a coil does not work, turning the primary round is the first thing to try.

## How far the light reached

![The photo turned so that the tube lies flat, the brightness along it and the calculated field](docs/assets/glow.png)

The photo contains one measurement. The tube touches the top of the coil and only the nearer part of it glows. Read along its axis, the light ends after 38 to 49 % of the length. Tubes 26 mm thick are sold in lengths of 438 and 590 mm, and I do not know which one this is, so the lit part is 17 to 29 cm long. In the photo a second hand is at the tube just before the place where the light ends. A body carries current to earth at this frequency, so the hand may have shortened or shifted the light. I cannot separate the two effects.

At that distance the calculated field without a tube is 0.9 to 2.7 kV/m. The films use the value in the middle, 1.5 kV/m, as the limit of the light (the gold line). A dark tube probably needs a stronger field to start than a lit one to go on. I have no value for that. If it needs three times more, the tube has to come within 12 cm of the coil, if ten times more, within 6 cm.

## What a metal ball on top would change

![Two coils side by side, without a ball and with a ball of 8 cm: the light reaches further with the ball](docs/assets/ball.webp)

Tesla coils usually carry a metal ball or ring. Ours had none. In the simulation a ball leaves the voltage as it is and changes the other values:

| | as built | ball of 4 cm | ball of 8 cm |
|---|---:|---:|---:|
| voltage | 4.4 kV | 4.4 kV | 4.4 kV |
| frequency | 3.23 MHz | 2.80 MHz | 2.20 MHz |
| reach of the light above the top | 17 to 29 cm | 18 to 32 cm | 22 to 41 cm |
| strongest field at the metal | 0.31 kV/mm | 0.20 kV/mm | 0.12 kV/mm |
| power from the supply | 3.5 W | 3.9 W | 5.0 W |

A larger piece of metal at the same voltage has a field that falls more slowly. If the field alone decided where the light ends, a ball of 8 cm would move that place 33 to 43 % further away.

## How hot the transistor gets

![Voltage at the top and heat in the transistor for supplies from 2 to 12 V](docs/assets/heat.png)

At 5 V the model puts 1.9 W into the transistor. A 2N2222 in a plastic case without a heat sink may take 0.625 W, so it can only run for short moments. At 2 V it gets 0.33 W and stays within the limit, with 2.1 kV at the top. When the transistor switches off, the energy left in the primary drives the collector to 76 V. There the junction of collector and base breaks down, and 56 % of the heat arises while the collector is above 70 V. Data sheets guarantee 30 V for the 2N2222 and 40 V for the 2N2222A (collector to emitter, base open), so the real transistor may break down earlier. With a breakdown at 40 V in place of 75 V the model still gives 3.9 kV and 1.7 W.

## Is the integrator right

![The same circuit calculated by this program and by ngspice, the curves lie on each other](docs/assets/ngspice.png)

The transistor model (Gummel-Poon, with charges and with the breakdown of both junctions) and the integrator (TR-BDF2 with Newton's method, 400 steps per period, compiled with numba) are part of this repository. ngspice calculates the same circuit independently. In the first 8 us the voltages at the top differ by 0.24 % of the peak (root mean square). After 30 us the amplitudes are 4372 and 4371 V and the frequencies 3.231 and 3.231 MHz. `slayer spice` repeats the comparison.

This checks the solution of the equations. It does not check whether our coil had these dimensions.

```mermaid
flowchart LR
    P[two photos] -->|dimensions with a range| C[coil.py: L, C, coupling, resistance]
    C --> T[circuit.py: transistor and coils in time]
    C --> F[field.py: field for 1 V]
    T -->|voltage at the top| E[field around the coil]
    F --> E
    P -->|where the light ends| E
    E --> G[where a tube glows]
```

The inductance is calculated in three ways: exact current sheet 0.987 mH, Wheeler's formula 0.981 mH, sum over all pairs of turns 0.980 mH. The self capacitance from Medhurst's table is 2.51 pF. The field map gives 2.07 pF if the voltage grows evenly along the wire and 2.79 pF for a quarter of a sine.

## The motor before the coil

![Four of us in May 2025 with a brushless motor made of bolts and copper wire](docs/diary/2025-05-30_brushless_motor.jpg)

The wire came from an earlier project. In May 2025 we built a small brushless motor from bolts. It did not survive a trip in a backpack, and its wire became the coil.

![Simulated motor with six bolts: the coils switch, the field turns ahead of the magnets, currents and torque on a scope](docs/assets/motor.gif)

The package `bldc` simulates a motor of this kind with six step commutation. All its values are assumptions because I have no data of ours, so this part shows the principle. With 5 V it reaches 5720 rpm without load, 90 % of that after 0.22 s. The dips in the torque come from the moments when the current moves from one phase to the next.

## What went wrong and what I changed

| Where | Mistake | Now |
|---|---|---|
| the motor, 2025 | fell apart in a backpack | the wire went into the coil |
| the coil, 2025 | no record of dimensions, voltages or waveforms | ranges from the photos, 150 simulated coils |
| ball on top | the first version added the capacitance of a free ball, 4.5 pF for 8 cm. The winding shades it | the field map gives 2.9 pF |
| transistor model | without the breakdown of collector and base the collector went to 222 V in a run with 9 V | both junctions break down, the collector stays at 76 V |
| Newton's method | the limit for one step was too small after switching and the solver gave up | the limit begins at the knee of the junction, Jacobians are tested against differences |
| film of the motor | the magnets were drawn 45 degrees off, exactly where the torque is zero | angle derived from the back voltage |

## Run it

```bash
git clone https://github.com/hapole0n/tesla-coil
cd tesla-coil
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[test,plots]"
slayer coil --diameter 32 --length 150 --turns 400 --supply 5
slayer start
slayer ball
pytest
```

The first start takes some seconds longer because numba compiles the integrator. `slayer results` calculates every number of this page and writes [results.json](results.json). With ngspice installed (`apt install ngspice`, `brew install ngspice`) the tests compare against it, without it this one test is skipped. `python tools/films.py` draws the pictures, the films are also in the [release](https://github.com/hapole0n/tesla-coil/releases/tag/v1.0.0) as mp4. [notebooks/coil.ipynb](notebooks/coil.ipynb) goes through the calculation step by step.

```python
from slayer import Circuit, Coil, simulate

run = simulate(Circuit(Coil(d=0.032, length=0.15, n=400), vcc=5.0), 40e-6)
end = run.last(8e-6)
print(run.frequency(end), run.peak(end), run.power(end))
```

## Structure

```text
src/slayer   coil (formulas), circuit (transistor, integrator), field (map), photo, spice, experiments, cli
src/bldc     six step motor
tests        36 tests: tables, energy balance, eigenvalues, Jacobians, ngspice, field of a sphere and of rings, photo, motor
data         one run of ngspice, for the chart
docs/diary   photos of 2025 and a build note
tools        films and charts
```

## Safety

We used a supply of a few volts and nothing here belongs on the mains. The voltage at the top is a few kilovolts at a few megahertz. A spark from it burns the skin, even if it does not feel like an electric shock. Keep phones, pacemakers and hearing aids away. The transistor gets hot enough to burn a finger.

## Limits

- The model of the coil has one resonance. A real winding has more, and people and tables nearby shift them.
- The parameters of the transistor are typical rounded values for a 2N2222. The data sheets allow 0.6 to 1 A, depending on the maker, and the model goes to almost 2 A. There it is an extrapolation.
- The lit tube and the two hands at it are not in the model. A glowing gas also conducts and changes the field, so 1.5 kV/m describes the end of the light in our photo and is no constant of the lamp.
- The field map has no wires, no breadboard and no people, only the coil above an earthed floor.

## About

Student club project, May and June 2025, Lublin University of Technology. Team: Oleh Kropyva, Dmytro Verheles, Anton Honchar, Denys Kril. The simulation, the tests and the films were written in December 2026.

The photos in `docs/diary/` were put into git in December 2026. Their commits carry the day of the mail with the photo and 12:00 as the hour, because the hour is not known. Everything else carries the day on which it was written. The build note is in [docs/diary/README.md](docs/diary/README.md).

The code is under the [MIT licence](LICENSE). The photos show the four of us and are not part of the licence.

Oleh Kropyva, mail@kropyva.com
