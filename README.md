# CPACS-RCE-Tutorials

Hands-on tutorials for collaborative aircraft design with [CPACS](https://cpacs.de) and
[RCE](https://rcenvironment.de). CPACS (Common Parametric Aircraft Configuration Schema) is an XML
data format that describes an aircraft and its analysis results. RCE (Remote Component Environment)
is a workflow environment that runs tools one after the other and passes files between them. Four
small Python tools (AC Designer, Structures, Aerodynamics, Performance) exchange a CPACS file and are
chained in RCE workflows, from a single tool run up to parameter studies of the aircraft range.

![RCE example](title_figure.png)

## What you need

| Software | Purpose | Get it |
|---|---|---|
| [pixi](https://pixi.sh) | installs Python and the CPACS libraries TiXI (XML access) and TiGL (geometry) | see below |
| RCE ≥ 10.5 | runs the workflows | [rcenvironment.de → Download](https://rcenvironment.de/pages/download.html) |
| Java ≥ 11 (64-bit) | required by RCE (not bundled with it) | e.g. [Adoptium Temurin](https://adoptium.net) or `apt install openjdk-17-jre` |

Tested on Windows and Linux with RCE 10.8.1.

## Setup (once, about 10 minutes)

**1. Install pixi**

- Windows (PowerShell): `powershell -ExecutionPolicy Bypass -c "irm -useb https://pixi.sh/install.ps1 | iex"`
- Linux/macOS: `curl -fsSL https://pixi.sh/install.sh | sh`

Open a new terminal afterwards.

**2. Get the tutorials and install the tools**

```bash
git clone https://github.com/DLR-SL/CPACS-RCE-Tutorials.git
cd CPACS-RCE-Tutorials
pixi install           # Python + TiXI + TiGL (large download, ~3 GB on disk)
pixi run test          # optional: checks all four tools
```

**3. Install and start RCE once**

Unpack (Windows: zip) or install (Linux: deb/rpm) RCE and start it once, so it creates its profile folder
(`%USERPROFILE%\.rce\default` or `~/.rce/default`). Keep it running.

**4. Register the tools in RCE**

```bash
pixi run install-rce-tools
```

The four tools appear immediately in the RCE palette under *TutorialTools*. Run this command again
whenever you move the repository folder.

**5. Open the workflows**

In RCE: *File → Import… → General → Existing Projects into Workspace*, select the folder `workflows`
of this repository, tick **Copy projects into workspace**, finish. The project `CPACS-RCE-Tutorials` now
shows up in the Project Explorer. You can change the copy freely, and the repository stays untouched.

The workflows write their results to `${dir:workspace}/CPACS-RCE-Tutorials`, that is, into the RCE
workspace folder. Only with the copy is this folder the project itself, so the results appear in the
Project Explorer.

## Tutorials

| Workflow | You learn | Start values asked at start |
|---|---|---|
| `01_simple_design.wf` | run a single tool, inspect the geometry in TiGL Viewer | wing area, aspect ratio |
| `02_DOE.wf` | design of experiments (Monte Carlo, 20 samples of wing area and aspect ratio) | – |
| `03_structures_I.wf` | chain two tools, read results with *XML Values* | wing area, aspect ratio |
| `03_structures_II.wf` | parametric study of the structural mass | wing area |
| `04_aerodynamics.wf` | lift-to-drag ratio over the aspect ratio (parametric study) | wing area, altitude, velocity, payload, take-off mass |
| `05_performance_I.wf` | the full chain: range of the aircraft, find the best aspect ratio | aspect ratio, wing area, altitude, velocity, payload, take-off mass |
| `05_performance_II.wf` | parametric study: range over aspect ratio and its optimum | wing area, altitude, velocity, payload, take-off mass |

Recommended start values for a realistic two-seat motor glider: wing area 15 m², aspect ratio 20,
altitude 500 m, velocity 40 m/s, payload 200 kg, take-off mass 850 kg. The take-off mass is fixed,
and whatever the structure and the payload leave of it is fuel. The AC Designer builds this aircraft by
scaling the wing of the Pilatus P-3, a training aircraft from the 1950s. The models behind the tools and
the expected results are explained in [docs/physics.md](docs/physics.md).
How a tool is connected to CPACS (a core without CPACS plus a wrapper around it) is explained in
[docs/tools.md](docs/tools.md).

Double-click a workflow, press *Execute* (green arrow) and enter the start values. The tasks are written
on the workflow canvas. Text output of the tools and of the *Evaluation* scripts appears in the
*Workflow Console*. CPACS results are written to the folders `0X_results` of the project. Every run is
also available in RCE's *Data Management Browser*.

Background on CPACS: M. Alder, E. Moerland, J. Jepsen, B. Nagel, *Recent Advances in Establishing a
Common Language for Aircraft Design with CPACS*, Aerospace Europe Conference 2020, Bordeaux,
[doi:10.5281/zenodo.23764824](https://doi.org/10.5281/zenodo.23764824) (open access).

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Tool missing in the palette | run `pixi run install-rce-tools` again and check that RCE uses the profile `default` |
| `Given project not found: CPACS-RCE-Tutorials` or `could not be found` | the project was not imported (step 5) |
| Tool fails with `pixi: not found` | RCE was started before pixi was installed: restart RCE |
| Results do not show up in the Project Explorer | the project was imported without *Copy projects into workspace*: delete it in RCE (do not delete its contents on disk) and import it again with the copy |
| Workflow shows *unknown component* | an older RCE version, or the tools were renamed (keep their names) |

## Running without GUI (optional)

The workflows without the TiGL Viewer can be run headless, e.g. for testing:

```bash
rce --batch "wf run -p placeholders.json /path/to/workflow.wf"
```

## License

Licensed under the [Apache License 2.0](LICENSE).
