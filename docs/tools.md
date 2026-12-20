# How a tool is built

Each tool consists of two parts:

| Part | File | Knows about CPACS? | Job |
|---|---|---|---|
| **Core** | `tools/<tool>/src/<tool>.py` | no | the actual computation, in the tool's own units and format |
| **Wrapper** | `tools/<tool>/main.py` | yes | translates between CPACS and the core |

```mermaid
flowchart LR
    RCE["RCE workflow"] -- "CPACS file" --> W1
    subgraph tool ["one tool"]
        W1["wrapper: read CPACS<br/>(TiXI, TiGL)"] -- "values in the core's<br/>units and format" --> C["core<br/>(no CPACS)"]
        C -- results --> W2["wrapper: write CPACS"]
    end
    W2 -- "CPACS file" --> RCE2["next tool"]
```

The core is written as if CPACS did not exist, and the wrapper translates between CPACS and the
core. This is how existing programs are usually connected to CPACS. The program stays as it is, and
only a thin wrapper is added around it.

## What the wrapper translates

The wrapper does everything that depends on CPACS:

- find the values in the CPACS file (XPaths, uIDs, TiGL for the geometry),
- convert them into the units and quantities the core expects, following the CPACS conventions,
- write the results back to the right place and document the change in the header.

| Tool | Wrapper reads and converts | Core computes | Wrapper writes |
|---|---|---|---|
| Structures | span from TiGL, area S = b² / AR, payload, maximum take-off mass | wing mass, fuel, span loading (CS-22) | `massBreakdown/mOEM`, `massBreakdown/fuel` |
| Aerodynamics | area, aspect ratio, masses, altitude, Mach number (passed on unchanged) | air density, CL, CD | `aeroPerformanceMap/cl`, `cd` |
| Performance | take-off mass = sum of the masses, L/D = CL / CD, velocity from Mach number and altitude | range (Breguet), flight time | `trajectory/global/distance` |

Aerodynamics and Performance show two ways of handling the flight condition. CPACS describes it by
altitude and Mach number, and defines both with the ICAO standard atmosphere (ISA). The Aerodynamics
core works with altitude and Mach number anyway, so the wrapper passes them on. The Performance core
expects a velocity in m/s, so the wrapper converts the Mach number with the ISA. In both cases the
core stays unchanged.

Only the **AC Designer** has no core, because its job is CPACS itself (see below).

## The AC Designer: an initializer

The analysis tools need an aircraft to work on, and the AC Designer creates it. A tool of this kind
is called an **initializer**. Its only input is its own tool-specific data in `/cpacs/toolspecific`
(wing area, aspect ratio, masses, flight state). From these few parameters it builds a complete CPACS
aircraft model. For this, it takes a template aircraft, scales the wing with TiGL and creates the
first entries of the mass breakdown and the aero map. Structures, Aerodynamics and Performance then
analyze this model.

The template is the wing of the **Pilatus P-3**, a training aircraft from the 1950s (data set by
Prof. Michel Guillaume, span 10 m, aspect ratio 6.2). The AC Designer scales it to the requested wing
area and aspect ratio, for the recommended start values to the wing of a two-seat motor glider
(15 m², aspect ratio 20). Starting from a known aircraft and scaling it is a common way to get a first
design.

In real aircraft design this is the job of a conceptual design tool. Such a tool works directly in
CPACS, so it has no separate core either. Usually the process does not stop after one pass. The
analysis results (a heavier wing, more drag) go back to the design tool, which **re-sizes** the
aircraft, and the analyses run again until the design no longer changes. Initializing, analyzing and
re-sizing together are called **aircraft synthesis**.

```mermaid
flowchart LR
    P["tool-specific<br/>parameters"] --> D["AC Designer<br/>(initialize, re-size)"]
    D -- "CPACS file" --> S["Structures"] --> A["Aerodynamics"] --> Perf["Performance"]
    Perf -. "results (synthesis loop,<br/>not part of these tutorials)" .-> D
```

The tutorials keep it simpler and stop after one pass. The take-off mass is fixed (850 kg) and the
fuel is what the other masses leave, so a heavier wing does not change the design itself. The loops in
the workflows (parametric study, design of experiments) only change the input parameters of the AC
Designer from the outside and do not feed analysis results back.

## Structure of a wrapper

Every wrapper has the same three steps, which you also find in the RCE tool integration (pre
script, command, post script):

```python
def run(self):
    self.preprocessing()   # read CPACS, convert to the core's input
    self.compute()         # call the core
    self.postprocessing()  # write the results to CPACS
```

Below `run()` follow the *CPACS helpers*: writing the change log entry, creating elements, saving.
They are the same in every tool, so you only need to read them once. Each tool keeps its own copy,
so a tool folder works on its own and can be used as a template for your own tool.

## Why the split pays off

- **Testing without CPACS.** `tools/test_physics.py` checks the physics of all cores directly,
  without a CPACS file, TiXI or TiGL. The tests per tool (`tools/<tool>/tests/`) run the wrapper the
  way RCE does.
- **Exchanging a model.** A better mass estimate only changes the Structures core. The wrapper and
  the other tools stay as they are, as long as the same values are written to CPACS.
- **Reusing a tool.** The core can also be used outside of CPACS and RCE, for example in a script or
  a notebook.

The physics of the cores is explained in [physics.md](physics.md).

## Further reading

- CPACS: M. Alder, E. Moerland, J. Jepsen, B. Nagel: *Recent Advances in Establishing a Common
  Language for Aircraft Design with CPACS*, Aerospace Europe Conference 2020,
  [doi:10.5281/zenodo.23764824](https://doi.org/10.5281/zenodo.23764824). Schema and documentation
  at [cpacs.de](https://cpacs.de), source on [GitHub](https://github.com/DLR-SL/CPACS).
- XPath, the path language the wrappers use to find values in the CPACS file:
  [MDN Web Docs](https://developer.mozilla.org/en-US/docs/Web/XPath).
- TiXI: [github.com/DLR-SC/tixi](https://github.com/DLR-SC/tixi).
- TiGL: M. Siggel, J. Kleinert, T. Stollenwerk, R. Maierl: *TiGL: An Open Source Computational
  Geometry Library for Parametric Aircraft Design*, Mathematics in Computer Science 13, 367–389, 2019,
  [doi:10.1007/s11786-019-00401-y](https://doi.org/10.1007/s11786-019-00401-y)
  (preprint [arXiv:1810.10795](https://arxiv.org/abs/1810.10795)).
- RCE: B. Boden et al.: *RCE: An Integration Environment for Engineering and Science*, SoftwareX 15,
  100759, 2021, [doi:10.1016/j.softx.2021.100759](https://doi.org/10.1016/j.softx.2021.100759)
  (preprint [arXiv:1908.03461](https://arxiv.org/abs/1908.03461)).
- Aircraft synthesis and sizing: the textbooks by Raymer and Torenbeek, listed in
  [physics.md](physics.md#further-reading).
