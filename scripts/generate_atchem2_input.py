#!/usr/bin/env python3
"""
Generate AtChem2 input files for prebiotic atmospheric chemistry simulation.

This script creates the necessary configuration files for AtChem2, including:
1. Chemical mechanism file (mechanism.fac)
2. Initial concentrations file (initConcs.config)
3. Model parameters file (model.parameters)
"""

import argparse
import os
import matplotlib.pyplot as plt
import pandas as pd


def generate_mechanism_file(output_file):
    """Generate chemical mechanism file for AtChem2."""

    # This is based on the chemistry described in the Simulation Plan
    reactions = [
        # N₂O formation and loss
        "NO + NH = N2O + H : 1.8e-11;",
        "N2O + H = N2 + OH : 1.5e-10 * EXP(-11200/TEMP);",
        # NOx chemistry
        "N + O2 = NO + O : 1.5e-11 * EXP(-3600/TEMP);",
        "N + NO = N2 + O : 2.1e-11 * EXP(100/TEMP);",
        "NO + O + M = NO2 + M : 9.0e-32 * (TEMP/300)^(-1.5) * C(M);",
        # HCN formation pathways
        "NO + CH = HCN + O : 1.2e-11;",
        "CH2 + N = HCN + H : 5.0e-11;",
        "CH3 + N = HCN + H2 : 7.0e-11 * EXP(200/TEMP);",
        "CH + CN = HCN + C : 6.0e-11;",
        "N2O + CH = HCN + NO : 2.6e-11;",
        # Hydrocarbon radical reactions
        "CH4 + O(1D) = CH3 + OH : 1.5e-10;",
        "CH3 + M = CH2 + H + M : 1.0e-8 * EXP(-15000/TEMP) * C(M);",
        "CH2 + M = CH + H + M : 1.0e-8 * EXP(-15000/TEMP) * C(M);",
        # Termination reactions
        "N + N + M = N2 + M : 2.8e-34 * EXP(500/TEMP) * C(M);",
        "H + H + M = H2 + M : 6.0e-33 * (TEMP/300)^(-1.0) * C(M);",
        "CO + OH = CO2 + H : 1.5e-13 * (1.0 + 0.6*P/1013.25);",
    ]

    # Create full mechanism file content
    lines = [
        "! AtChem2 Mechanism File for Prebiotic Chemistry Simulation",
        "! Based on: Airapetian et al., 2016",
        "",
        "! Inorganic species",
        "DEFVAR CONST M",
        "DEFVAR N2",
        "DEFVAR CO2",
        "DEFVAR CH4",
        "DEFVAR H2",
        "DEFVAR N",
        "DEFVAR O",
        "DEFVAR H",
        "",
        "! Radicals",
        "DEFVAR CH",
        "DEFVAR CH2",
        "DEFVAR CH3",
        "DEFVAR CN",
        "DEFVAR OH",
        "DEFVAR NH",
        "DEFVAR O(1D)",
        "",
        "! Prebiotic species",
        "DEFVAR HCN",
        "DEFVAR N2O",
        "DEFVAR NO",
        "DEFVAR NO2",
        "",
        "! Reaction rates",
        *reactions,
    ]

    # Write to file
    with open(output_file, "w") as f:
        f.write("\n".join(lines))

    print(f"AtChem2 mechanism file written to: {output_file}")


def generate_initial_concentrations(output_file):
    """Generate initial concentrations file for AtChem2."""

    # Initial concentrations, roughly corresponding to a prebiotic atmosphere at 0.1 atm
    # Most trace species are initialized at very low values
    species = [
        # Major components
        ("N2", "8.0e+17"),  # 80% of atmosphere
        ("CO2", "1.5e+17"),  # 15% of atmosphere
        ("CH4", "5.0e+16"),  # 5% of atmosphere
        ("M", "1.0e+18"),  # Total number density
        # Trace species
        ("H2", "1.0e+10"),
        ("N", "1.0e+02"),
        ("O", "1.0e+02"),
        ("H", "1.0e+02"),
        # Radicals (very low initial concentrations)
        ("CH", "0.0"),
        ("CH2", "0.0"),
        ("CH3", "0.0"),
        ("CN", "0.0"),
        ("OH", "0.0"),
        ("NH", "0.0"),
        ("O(1D)", "0.0"),
        # Product species (initially zero)
        ("HCN", "0.0"),
        ("N2O", "0.0"),
        ("NO", "0.0"),
        ("NO2", "0.0"),
    ]

    # Create file content
    lines = [
        "! Initial concentrations for AtChem2 (molecules/cm3)",
        "! Represents prebiotic atmosphere at ~0.1 atm",
        "",
    ]

    for spec, conc in species:
        lines.append(f"{spec:<10} {conc}")

    # Write to file
    with open(output_file, "w") as f:
        f.write("\n".join(lines))

    print(f"AtChem2 initial concentrations file written to: {output_file}")


def generate_model_parameters(output_file):
    """Generate model parameters file for AtChem2."""

    # Basic parameters for the simulation
    lines = [
        "! AtChem2 model parameters",
        "! For prebiotic atmosphere simulation",
        "",
        "TEMP = 250.0",  # K, stratospheric temperature
        "P = 100.0",  # mbar, ~0.1 atm
        "PRESS = 0.1",  # atm
        "RH = 20.0",  # % relative humidity
        "H2O = 1.0e15",  # molec/cm3 water vapor
        "",
        "! Simulation parameters",
        "GSTEP = 1800.0",  # timestep - 30 minutes
        "TEND = 1728000.0",  # 20 days simulation time
    ]

    # Write to file
    with open(output_file, "w") as f:
        f.write("\n".join(lines))

    print(f"AtChem2 model parameters file written to: {output_file}")


def visualize_initial_concentrations(output_file, output_dir):
    """Visualize initial concentrations from the generated file."""
    df = pd.read_csv(
        output_file,
        delim_whitespace=True,
        header=None,
        names=["Species", "Concentration"],
        skip_blank_lines=True,
    )
    plt.style.use("ggplot")
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 14,
            "axes.titlesize": 18,
            "axes.titleweight": "bold",
            "axes.labelsize": 16,
            "axes.labelweight": "medium",
            "legend.fontsize": 12,
            "xtick.labelsize": 12,
            "ytick.labelsize": 12,
            "lines.linewidth": 3,
            "grid.alpha": 0.5,
            "grid.linestyle": "--",
        }
    )

    # Plot initial concentrations
    plt.figure(figsize=(12, 8))
    plt.bar(df["Species"], df["Concentration"], color="#1f77b4", alpha=0.8)
    plt.yscale("log")
    plt.xlabel("Species", fontsize=16)
    plt.ylabel("Concentration (molecules/cm³)", fontsize=16)
    plt.title(
        "Initial Concentrations of Atmospheric Species", fontsize=18, fontweight="bold"
    )
    plt.xticks(rotation=45, ha="right", fontsize=12)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "initial_concentrations.png"), dpi=300)
    plt.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate AtChem2 input files for prebiotic chemistry simulation."
    )

    parser.add_argument(
        "--output-dir", "-o", default=".", help="Output directory for AtChem2 files"
    )

    args = parser.parse_args()

    # Create output directory if it doesn't exist
    os.makedirs(args.output_dir, exist_ok=True)

    # Generate input files
    mechanism_file = os.path.join(args.output_dir, "mechanism.fac")
    init_concs_file = os.path.join(args.output_dir, "initConcs.config")
    model_params_file = os.path.join(args.output_dir, "model.parameters")

    generate_mechanism_file(mechanism_file)
    generate_initial_concentrations(init_concs_file)
    generate_model_parameters(model_params_file)

    # Visualize initial concentrations
    visualize_initial_concentrations(init_concs_file, args.output_dir)

    print("All AtChem2 input files generated successfully.")

    return 0


if __name__ == "__main__":
    exit(main())
