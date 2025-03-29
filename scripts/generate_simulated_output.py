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


def generate_simulated_output(input_dir, output_file, simulation_days=20):
    """Generate simulated AtChem2 output based on photolysis rates."""
    photolysis_file = os.path.join(input_dir, "photolysis.config")

    if not os.path.exists(photolysis_file):
        print(f"Error: Photolysis file not found at {photolysis_file}")
        return False

    # Read ionization rates
    rates = read_photolysis_rates(photolysis_file)
    if not rates:
        print("Failed to read photolysis rates.")
        return False

    # Generate time points (hourly for 20 days)
    hours = simulation_days * 24
    time_h = np.arange(hours + 1)
    time_s = time_h * 3600

    # Base production rates (molecules/cm³/hour) - simplified model
    # These are approximations based on expected chemistry
    base_rates = {
        "HCN": 0.02,  # HCN production rate per ionization
        "N2O": 0.05,  # N2O production rate per ionization
        "NO": 0.1,  # NO production rate per ionization
        "NO2": 0.02,  # NO2 production rate per ionization
        "NH": 0.01,  # NH production rate per ionization
    }

    # Scale rates based on ionization rates from photolysis file
    # The total ionization rate is the sum of all photolysis rates
    total_ionization = sum(rates.values())

    # Initialize data frame with time
    data = {"time": time_s}

    # Generate concentration profiles for each species
    for species, base_rate in base_rates.items():
        # Calculate production rate based on total ionization
        production_rate = base_rate * total_ionization

        # Simple kinetic model: exponential approach to steady state
        # C(t) = C_steady * (1 - exp(-k*t))
        k = 0.01  # rate constant (h⁻¹)
        steady_state = production_rate / k * 100  # molecules/cm³

        # Add noise to make it more realistic
        noise = np.random.normal(0, steady_state * 0.05, len(time_h))

        # Calculate concentration profile
        conc = steady_state * (1 - np.exp(-k * time_h)) + noise
        conc[conc < 0] = 0  # No negative concentrations

        # Add to dataframe
        data[species] = conc

    # Create DataFrame
    df = pd.DataFrame(data)

    # Save to CSV file
    df.to_csv(output_file, index=False)
    print(f"Generated simulated output file: {output_file}")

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
    args = parser.parse_args()

    # Create output directory if it doesn't exist
    os.makedirs(args.output_dir, exist_ok=True)

    # Generate simulated output for no-field case
    nofield_output = os.path.join(args.output_dir, "nofield_output.csv")
    success1 = generate_simulated_output(args.nofield, nofield_output)

    # Generate simulated output for with-field case
    withfield_output = os.path.join(args.output_dir, "withfield_output.csv")
    success2 = generate_simulated_output(args.withfield, withfield_output)

    return 0 if (success1 and success2) else 1


if __name__ == "__main__":
    exit(main())
