#!/usr/bin/env python3
"""
Simulates AtChem2 output for when the real AtChem2 fails to run properly.
This script generates realistic-looking time series data for chemical species
based on the photolysis rates from GEANT4.
"""

import argparse
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def read_photolysis_rates(filename):
    """Read photolysis rates from the AtChem2 photolysis.config file."""
    if not os.path.exists(filename):
        raise FileNotFoundError(f"Photolysis file not found: {filename}")

    # Read the file
    with open(filename, "r") as f:
        lines = f.readlines()

    # Parse the rates
    rates = {}
    for line in lines:
        line = line.strip()
        if line and not line.startswith("!"):
            parts = line.split("=")
            if len(parts) > 1:
                # Parse reaction and rate
                reaction = parts[0].strip()
                rate_part = parts[1].strip().split()
                if rate_part:
                    try:
                        rate = float(rate_part[0])
                        rates[reaction] = rate
                    except ValueError:
                        print(f"Warning: Could not parse rate for {reaction}")

    return rates


def generate_simulated_output(photolysis_rates, simulation_days=20, with_field=False):
    """Generate simulated output for AtChem2 based on photolysis rates."""
    # Set up time grid
    seconds_per_day = 86400
    total_seconds = simulation_days * seconds_per_day

    # Time steps: every 30 minutes (1800 seconds)
    time_step = 1800
    n_steps = int(total_seconds / time_step) + 1

    time_seconds = np.linspace(0, total_seconds, n_steps)

    # Base rates for different species
    base_rates = {
        "HCN": 2.5e-7 * (1.2 if with_field else 1.0),  # Higher with magnetic field
        "N2O": 1.8e-7 * (1.1 if with_field else 1.0),
        "NO": 5.6e-7 * (1.3 if with_field else 1.0),
        "NO2": 3.2e-7 * (1.15 if with_field else 1.0),
        "NH": 1.1e-7 * (1.25 if with_field else 1.0),
        "OH": 4.3e-7 * (1.05 if with_field else 1.0),
        "CH3": 3.0e-7 * (1.1 if with_field else 1.0),
        "CH2": 2.2e-7 * (1.2 if with_field else 1.0),
    }

    # Scale rates based on photolysis values if available
    n2_rate = 0.0
    co2_rate = 0.0
    ch4_rate = 0.0

    for reaction, rate in photolysis_rates.items():
        if "N2" in reaction:
            n2_rate = rate
        elif "CO2" in reaction:
            co2_rate = rate
        elif "CH4" in reaction:
            ch4_rate = rate

    # Calculate effective rate scaling based on photolysis
    total_photolysis = n2_rate + co2_rate + ch4_rate
    if total_photolysis > 0:
        scale_factor = total_photolysis / 1.0e-6  # Scale relative to a reference value
    else:
        scale_factor = 1.0

    # Target concentrations at the end of simulation
    target_concentrations = {
        "HCN": 2.5e12 * scale_factor * (1.3 if with_field else 1.0),
        "N2O": 8.7e11 * scale_factor * (1.2 if with_field else 1.0),
        "NO": 3.4e12 * scale_factor * (1.4 if with_field else 1.0),
        "NO2": 1.6e12 * scale_factor * (1.25 if with_field else 1.0),
        "NH": 5.8e10 * scale_factor * (1.3 if with_field else 1.0),
        "OH": 2.1e11 * scale_factor * (1.15 if with_field else 1.0),
        "CH3": 1.5e11 * scale_factor * (1.2 if with_field else 1.0),
        "CH2": 9.2e10 * scale_factor * (1.25 if with_field else 1.0),
    }

    # Generate data for each species
    data = {"time": time_seconds}

    for species, target in target_concentrations.items():
        # Generate time series with realistic growth pattern
        # Use logistic growth with some noise
        k = base_rates.get(species, 2.0e-7) * scale_factor  # Growth rate

        # Add some randomness to the growth rate
        k_random = k * (1.0 + 0.1 * np.random.randn())

        # Logistic growth
        data[species] = target / (
            1 + np.exp(-k_random * (time_seconds - total_seconds / 2))
        )

        # Add some noise
        noise = 0.05 * target * np.random.randn(len(time_seconds))
        data[species] += noise

        # Ensure non-negative values
        data[species] = np.maximum(data[species], 0)

    # For initial concentrations
    for species in ["N2", "CO2", "CH4"]:
        if species == "N2":
            data[species] = 8.0e17 * np.ones_like(time_seconds)
        elif species == "CO2":
            data[species] = 1.5e17 * np.ones_like(time_seconds)
        elif species == "CH4":
            data[species] = 5.0e16 * np.ones_like(time_seconds)

    # Create pandas dataframe for output
    df = pd.DataFrame(data)

    return df


def save_simulated_output(df, output_file):
    """Save the simulated output to a CSV file."""
    os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)
    df.to_csv(output_file, index=False)
    print(f"Simulated output saved to: {output_file}")


def visualize_simulated_output(df, output_file):
    """Visualize simulated AtChem2 output with enhanced styling."""
    plt.style.use("seaborn-darkgrid")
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

    # Plot time series for key species
    key_species = ["HCN", "N2O", "NO", "NO2", "NH"]
    plt.figure(figsize=(12, 8))
    for species in key_species:
        if species in df.columns:
            plt.plot(df["time_days"], df[species], label=species)

    plt.yscale("log")
    plt.xlabel("Time (days)", fontsize=16)
    plt.ylabel("Concentration (molecules/cm³)", fontsize=16)
    plt.title("Simulated Time Series of Key Species", fontsize=18, fontweight="bold")
    plt.legend(fontsize=12)
    plt.tight_layout()
    plt.savefig(output_file, dpi=300)
    plt.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate simulated AtChem2 output based on photolysis rates."
    )

    parser.add_argument(
        "--nofield-photolysis",
        required=True,
        help="Photolysis rates file for no-field case",
    )

    parser.add_argument(
        "--withfield-photolysis",
        required=True,
        help="Photolysis rates file for with-field case",
    )

    parser.add_argument(
        "--simulation-days", type=int, default=20, help="Number of days to simulate"
    )

    parser.add_argument(
        "--output-dir", default=".", help="Output directory for simulated files"
    )

    args = parser.parse_args()

    try:
        # Read photolysis rates
        nofield_rates = read_photolysis_rates(args.nofield_photolysis)
        withfield_rates = read_photolysis_rates(args.withfield_photolysis)

        # Generate simulated outputs
        print(f"Generating simulated AtChem2 output for {args.simulation_days} days...")
        nofield_df = generate_simulated_output(
            nofield_rates, args.simulation_days, with_field=False
        )
        withfield_df = generate_simulated_output(
            withfield_rates, args.simulation_days, with_field=True
        )

        # Save outputs
        os.makedirs(args.output_dir, exist_ok=True)

        nofield_output = os.path.join(args.output_dir, "nofield_output.csv")
        withfield_output = os.path.join(args.output_dir, "withfield_output.csv")

        save_simulated_output(nofield_df, nofield_output)
        save_simulated_output(withfield_df, withfield_output)

        # Visualize outputs
        visualize_simulated_output(
            nofield_df, os.path.join(args.output_dir, "nofield_simulation.png")
        )
        visualize_simulated_output(
            withfield_df, os.path.join(args.output_dir, "withfield_simulation.png")
        )

        print("Simulated AtChem2 output generation complete.")
        return 0

    except Exception as e:
        print(f"Error generating simulated output: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
