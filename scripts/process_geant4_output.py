#!/usr/bin/env python3
"""
Process GEANT4 output and prepare ionization rates for AtChem2.
This script reads the ROOT/CSV output from the GEANT4 simulation and
calculates ionization rates for N2, CO2, and CH4.
"""

import argparse
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import integrate


def read_geant4_data(filename):
    """Read GEANT4 ionization data from ROOT or CSV file."""
    # Check file extension
    _, ext = os.path.splitext(filename)

    if ext.lower() == ".root":
        try:
            import uproot

            with uproot.open(filename) as f:
                # Extract ionization altitude histogram
                ion_hist = f["IonAltitude"]
                edges = ion_hist.axis().edges()
                values = ion_hist.values()

                # Convert to DataFrame for easier processing
                df = pd.DataFrame(
                    {"altitude_km": edges[:-1], "ionization_events": values}
                )
                return df
        except ImportError:
            print("Error: uproot package required for reading ROOT files")
            return None
    elif ext.lower() == ".csv":
        # Assume CSV has columns for altitude and counts
        df = pd.read_csv(filename)
        return df
    else:
        print(f"Error: Unsupported file format: {ext}")
        return None


def calculate_ionization_rates(data, proton_flux, material_fractions):
    """
    Calculate ionization rates for each atmospheric component.

    Parameters:
    -----------
    data : DataFrame
        Data with altitude and ionization events
    proton_flux : float
        Incident proton flux (protons/cm²/s)
    material_fractions : dict
        Dictionary with material fractions (e.g., {'N2': 0.8, 'CO2': 0.15, 'CH4': 0.05})

    Returns:
    --------
    DataFrame with ionization rates for each component
    """
    # Calculate total ionization events
    total_events = data["ionization_events"].sum()

    # Scale by proton flux to get ionizations/cm³/s
    # This is a simplification - in reality would need volume information
    volume = 10e15  # 10×10×10 km³ in cm³
    ionization_density = total_events * proton_flux / volume  # ion/cm³/s

    # Calculate rates for each component based on fractions
    # This assumes ionization probability proportional to volume fraction
    # A more accurate calculation would use ionization cross-sections
    rates = {}
    for material, fraction in material_fractions.items():
        rates[material] = ionization_density * fraction

    # Create output DataFrame
    result = pd.DataFrame(
        {
            "material": list(rates.keys()),
            "ionization_rate": list(rates.values()),
            "units": "cm⁻³ s⁻¹",
        }
    )

    return result


def generate_atchem2_photolysis(rates, output_file):
    """
    Generate AtChem2 photolysis input file from ionization rates.

    Parameters:
    -----------
    rates : DataFrame
        DataFrame with ionization rates
    output_file : str
        Output filename for AtChem2 photolysis file
    """
    # Map materials to photolysis reactions
    reactions = {
        "N2": "N2 + hv = N + N",
        "CO2": "CO2 + hv = CO + O(1D)",
        "CH4": "CH4 + hv = CH3 + H",
    }

    # Create photolysis file content
    lines = [
        "! Cosmic ray ionization as pseudo-photolysis reactions",
        "! Generated from GEANT4 simulation",
        "! J-values in s^-1",
        "",
    ]

    for _, row in rates.iterrows():
        material = row["material"]
        if material in reactions:
            rate = row["ionization_rate"]
            reaction = reactions[material]
            lines.append(f"{reaction:<30} {rate:.6e}")

    # Write to file
    with open(output_file, "w") as f:
        f.write("\n".join(lines))

    print(f"AtChem2 photolysis file written to: {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Process GEANT4 output for AtChem2 integration."
    )

    parser.add_argument(
        "--input", "-i", required=True, help="Input GEANT4 data file (.root or .csv)"
    )
    parser.add_argument(
        "--output",
        "-o",
        default="photolysis.config",
        help="Output AtChem2 photolysis configuration file",
    )
    parser.add_argument(
        "--flux",
        "-f",
        type=float,
        default=1e6,
        help="Incident proton flux (protons/cm²/s)",
    )
    parser.add_argument(
        "--plot", "-p", action="store_true", help="Generate visualization plots"
    )

    args = parser.parse_args()

    # Read GEANT4 data
    data = read_geant4_data(args.input)
    if data is None:
        return 1

    # Define material fractions (from detector construction)
    material_fractions = {"N2": 0.80, "CO2": 0.15, "CH4": 0.05}

    # Calculate ionization rates
    rates = calculate_ionization_rates(data, args.flux, material_fractions)

    # Generate AtChem2 photolysis file
    generate_atchem2_photolysis(rates, args.output)

    # Optional: generate visualization
    if args.plot:
        plt.figure(figsize=(10, 6))

        # Ionization altitude distribution
        plt.subplot(1, 2, 1)
        plt.bar(data["altitude_km"], data["ionization_events"])
        plt.xlabel("Altitude (km)")
        plt.ylabel("Ionization Events")
        plt.title("Ionization Altitude Distribution")

        # Ionization rates by component
        plt.subplot(1, 2, 2)
        plt.bar(rates["material"], rates["ionization_rate"])
        plt.xlabel("Material")
        plt.ylabel("Ionization Rate (cm⁻³ s⁻¹)")
        plt.title("Ionization Rates")

        plt.tight_layout()
        plt.savefig("ionization_analysis.png")
        plt.close()

        print("Plots saved to ionization_analysis.png")

    return 0


if __name__ == "__main__":
    exit(main())
