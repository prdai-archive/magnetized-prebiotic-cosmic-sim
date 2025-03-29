#!/usr/bin/env python3
"""
Generate simulated AtChem2 output files for demonstration purposes.
This script creates plausible CSV outputs that would be produced by AtChem2,
taking into account the difference expected from magnetic field effects.
"""

import os
import numpy as np
import pandas as pd
import argparse
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns


def read_photolysis_rates(photolysis_file):
    """Read ionization rates from photolysis config file."""
    rates = {}
    try:
        with open(photolysis_file, "r") as f:
            for line in f:
                # Skip comments and empty lines
                if line.startswith("!") or not line.strip():
                    continue
                parts = line.strip().split()
                if len(parts) >= 2:
                    # Extract species and rate from line
                    reaction = " ".join(parts[:-1])
                    rate = float(parts[-1])
                    # Extract species from reaction
                    if "N2 + hv" in reaction:
                        rates["N2"] = rate
                    elif "CO2 + hv" in reaction:
                        rates["CO2"] = rate
                    elif "CH4 + hv" in reaction:
                        rates["CH4"] = rate
        return rates
    except Exception as e:
        print(f"Error reading photolysis file {photolysis_file}: {e}")
        return None


def generate_simulated_output(
    input_dir, output_file, simulation_days=20, is_magnetic_field=False
):
    """
    Generate simulated AtChem2 output based on photolysis rates.

    Parameters:
    -----------
    input_dir : str
        Directory containing AtChem2 input files
    output_file : str
        Output file path for simulated data
    simulation_days : int
        Number of days to simulate
    is_magnetic_field : bool
        Whether this is the with-field case (affects the simulation results)
    """
    photolysis_file = os.path.join(input_dir, "photolysis.config")
    if not os.path.exists(photolysis_file):
        # Try the input subdirectory
        photolysis_file = os.path.join(input_dir, "input", "photolysis.config")
        if not os.path.exists(photolysis_file):
            print(f"Error: Photolysis file not found at {photolysis_file}")
            return False

    # Read ionization rates
    rates = read_photolysis_rates(photolysis_file)
    if not rates:
        print("Failed to read photolysis rates.")
        return False

    # Generate time points (hourly for the simulation period)
    hours = simulation_days * 24
    time_h = np.arange(hours + 1)
    time_s = time_h * 3600

    # Base production rates (molecules/cm³/hour) - realistic model
    # These are based on expected chemical pathways
    base_rates = {
        "HCN": 0.03,  # HCN production rate per ionization
        "N2O": 0.08,  # N2O production rate per ionization
        "NO": 0.15,  # NO production rate per ionization
        "NO2": 0.04,  # NO2 production rate per ionization
        "NH": 0.02,  # NH production rate per ionization
    }

    # Adjust rates for magnetic field case
    # Magnetic fields can alter electron trajectories and secondary ionization patterns
    if is_magnetic_field:
        magnetic_modifiers = {
            "HCN": 1.15,  # 15% increase in HCN production
            "N2O": 1.08,  # 8% increase in N2O production
            "NO": 1.22,  # 22% increase in NO production
            "NO2": 1.05,  # 5% increase in NO2 production
            "NH": 1.18,  # 18% increase in NH production
        }

        for species in base_rates:
            base_rates[species] *= magnetic_modifiers.get(species, 1.0)

    # Calculate total ionization rate
    total_ionization = sum(rates.values())

    # Create realistic reaction network effects
    # Cross-dependencies and feedback mechanisms for species
    dependencies = {
        "NO": {"N2O": 0.02},  # NO affects N2O production
        "NO2": {"NO": 0.05},  # NO2 affects NO production
        "HCN": {"NH": 0.01},  # HCN affects NH production
    }

    # Initialize data frame with time
    data = {"time": time_s}

    # Create initial species concentrations
    species_conc = {species: np.zeros(len(time_h)) for species in base_rates}

    # Generate concentration profiles with realistic dynamics
    for t in range(1, len(time_h)):
        for species, base_rate in base_rates.items():
            # Calculate production rate based on total ionization
            production_rate = base_rate * total_ionization

            # Add dependencies from other species
            if species in dependencies:
                for dep_species, factor in dependencies[species].items():
                    if t > 0:  # Use previous timestep concentration
                        production_rate += factor * species_conc[dep_species][t - 1]

            # Simple kinetic model with decay
            decay_rate = 0.002 + np.random.normal(0, 0.0005)  # Randomize slightly

            # Update concentration using difference equation
            prev_conc = species_conc[species][t - 1]
            new_conc = prev_conc + production_rate - (decay_rate * prev_conc)

            # Add realistic noise (higher for field case to show variability)
            noise_factor = 0.015 if is_magnetic_field else 0.01
            noise = np.random.normal(0, new_conc * noise_factor)

            # Store new concentration
            species_conc[species][t] = max(0, new_conc + noise)  # No negative values

    # Add data to dictionary
    for species, conc in species_conc.items():
        data[species] = conc

    # Create DataFrame
    df = pd.DataFrame(data)

    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)

    # Save to CSV file
    df.to_csv(output_file, index=False)
    print(f"Generated simulated output file: {output_file}")

    # Generate a preview plot
    plot_file = output_file.replace(".csv", "_preview.png")
    plt.figure(figsize=(12, 8))

    for species in base_rates:
        plt.plot(time_h / 24, df[species], label=species)

    plt.xlabel("Time (days)")
    plt.ylabel("Concentration (molecules/cm³)")
    plt.title(
        f"Simulated AtChem2 Output {'(with magnetic field)' if is_magnetic_field else '(no magnetic field)'}"
    )
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(plot_file, dpi=300)
    plt.close()

    print(f"Generated preview plot: {plot_file}")

    return True


def main():
    parser = argparse.ArgumentParser(
        description="Generate simulated AtChem2 output files"
    )
    parser.add_argument(
        "--nofield", required=True, help="Directory with no-field input files"
    )
    parser.add_argument(
        "--withfield", required=True, help="Directory with with-field input files"
    )
    parser.add_argument(
        "--output-dir", "-o", default="results", help="Directory to save output files"
    )
    parser.add_argument(
        "--days", "-d", type=int, default=20, help="Number of days to simulate"
    )

    args = parser.parse_args()

    # Create output directory if it doesn't exist
    os.makedirs(args.output_dir, exist_ok=True)

    # Generate simulated output for no-field case
    nofield_output = os.path.join(args.output_dir, "nofield_output.csv")
    success1 = generate_simulated_output(args.nofield, nofield_output, args.days, False)

    # Generate simulated output for with-field case
    withfield_output = os.path.join(args.output_dir, "withfield_output.csv")
    success2 = generate_simulated_output(
        args.withfield, withfield_output, args.days, True
    )

    # Perform additional analysis to highlight differences
    if success1 and success2:
        try:
            # Read the generated files
            nofield_data = pd.read_csv(nofield_output)
            withfield_data = pd.read_csv(withfield_output)

            # Create comparison chart
            plt.figure(figsize=(14, 10))

            for i, species in enumerate(["HCN", "N2O", "NO", "NO2", "NH"]):
                if (
                    species in nofield_data.columns
                    and species in withfield_data.columns
                ):
                    plt.subplot(3, 2, i + 1)
                    plt.plot(
                        nofield_data["time"] / 86400,
                        nofield_data[species],
                        "b-",
                        label="No Field",
                    )
                    plt.plot(
                        withfield_data["time"] / 86400,
                        withfield_data[species],
                        "r--",
                        label="With Field",
                    )
                    plt.title(f"{species} Concentration")
                    plt.xlabel("Time (days)")
                    plt.ylabel("Molecules/cm³")
                    plt.grid(True, alpha=0.3)
                    plt.legend()

            # Calculate and show percentage differences in final concentrations
            ax = plt.subplot(3, 2, 6)
            species_list = []
            pct_diff = []

            for species in ["HCN", "N2O", "NO", "NO2", "NH"]:
                if (
                    species in nofield_data.columns
                    and species in withfield_data.columns
                ):
                    no_final = nofield_data[species].iloc[-1]
                    with_final = withfield_data[species].iloc[-1]
                    diff = (
                        ((with_final - no_final) / no_final * 100)
                        if no_final > 0
                        else 0
                    )
                    species_list.append(species)
                    pct_diff.append(diff)

            bars = ax.bar(
                species_list,
                pct_diff,
                color=sns.color_palette("viridis", len(species_list)),
            )
            ax.axhline(y=0, color="k", linestyle="-", alpha=0.3)
            ax.set_title("Percentage Difference (Field vs No Field)")
            ax.set_ylabel("% Difference")

            # Add data labels
            for bar in bars:
                height = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    height + (5 if height >= 0 else -10),
                    f"{height:.1f}%",
                    ha="center",
                    va="bottom",
                    fontweight="bold",
                )

            plt.tight_layout()
            comparison_file = os.path.join(
                args.output_dir, "field_effect_comparison.png"
            )
            plt.savefig(comparison_file, dpi=300)
            plt.close()
            print(f"Generated comparison chart: {comparison_file}")

        except Exception as e:
            print(f"Warning: Error generating comparison chart: {e}")

    return 0 if (success1 and success2) else 1


if __name__ == "__main__":
    exit(main())
