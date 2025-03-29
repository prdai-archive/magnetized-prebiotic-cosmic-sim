#!/usr/bin/env python3
"""
Process GEANT4 output and prepare ionization rates for AtChem2.
This script reads the ROOT/CSV output from the GEANT4 simulation and
calculates ionization rates for N2, CO2, and CH4.
"""

import argparse
import os
import pandas as pd
import matplotlib

# Force matplotlib to use a non-interactive backend for reliable image generation
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

# Set Seaborn style
sns.set_theme(style="whitegrid")
plt.rcParams.update({"font.size": 12})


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
        except Exception as e:
            print(f"Error reading ROOT file: {e}")
            return None
    elif ext.lower() == ".csv":
        # Assume CSV has columns for altitude and counts
        try:
            df = pd.read_csv(filename)
            return df
        except Exception as e:
            print(f"Error reading CSV file: {e}")
            return None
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

    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)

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
    parser.add_argument(
        "--output-dir",
        "-d",
        default=".",
        help="Directory to save visualization outputs",
    )

    args = parser.parse_args()

    # Read GEANT4 data
    print(f"Reading GEANT4 data from {args.input}...")
    data = read_geant4_data(args.input)
    if data is None:
        print("Failed to read input data.")
        return 1

    # Define material fractions (from detector construction)
    material_fractions = {"N2": 0.80, "CO2": 0.15, "CH4": 0.05}

    # Calculate ionization rates
    print("Calculating ionization rates...")
    rates = calculate_ionization_rates(data, args.flux, material_fractions)

    # Generate AtChem2 photolysis file
    generate_atchem2_photolysis(rates, args.output)

    # Optional: generate visualization
    if args.plot:
        print("Generating visualizations...")
        # Create output directory if it doesn't exist
        os.makedirs(args.output_dir, exist_ok=True)

        # Use seaborn for better styling
        fig = plt.figure(figsize=(12, 10))

        # Ionization altitude distribution
        ax1 = plt.subplot(2, 1, 1)
        sns.barplot(
            x=data["altitude_km"],
            y=data["ionization_events"],
            ax=ax1,
            color="cornflowerblue",
        )
        ax1.set_xlabel("Altitude (km)", fontsize=14)
        ax1.set_ylabel("Ionization Events", fontsize=14)
        ax1.set_title(
            "Ionization Altitude Distribution", fontsize=16, fontweight="bold"
        )

        # Add grid
        ax1.grid(True, linestyle="--", alpha=0.7)

        # Limit x labels for better readability
        if len(data["altitude_km"]) > 20:
            ax1.set_xticks(ax1.get_xticks()[::2])

        # Ionization rates by component
        ax2 = plt.subplot(2, 1, 2)
        colors = sns.color_palette("Set2", len(rates["material"]))
        bars = sns.barplot(
            x=rates["material"],
            y=rates["ionization_rate"],
            ax=ax2,
            palette=colors,
            width=0.6,
        )
        ax2.set_xlabel("Atmospheric Component", fontsize=14)
        ax2.set_ylabel("Ionization Rate (cm⁻³ s⁻¹)", fontsize=14)
        ax2.set_title(
            "Ionization Rates by Atmospheric Component", fontsize=16, fontweight="bold"
        )

        # Add value labels on top of bars
        for i, bar in enumerate(bars.patches):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + bar.get_height() * 0.05,
                f"{rates['ionization_rate'][i]:.2e}",
                ha="center",
                fontsize=10,
                fontweight="bold",
            )

        # Add info about simulation parameters
        fig.text(
            0.5,
            0.02,
            f"Simulation with proton flux: {args.flux:.1e} protons/cm²/s",
            ha="center",
            fontsize=12,
        )

        plt.tight_layout(rect=[0, 0.03, 1, 0.97])

        # Save to both the current directory and the specified output directory
        figure_path = os.path.join(args.output_dir, "ionization_analysis.png")
        plt.savefig(figure_path, dpi=300, bbox_inches="tight")

        # If output_dir is not the current directory, also save to current directory
        if args.output_dir != "." and args.output_dir != os.getcwd():
            plt.savefig("ionization_analysis.png", dpi=300, bbox_inches="tight")

        plt.close()
        print(f"Plots saved to {figure_path}")

        # Create a pie chart showing the material fractions
        plt.figure(figsize=(8, 8))
        plt.pie(
            material_fractions.values(),
            labels=[f"{m} ({f * 100:.1f}%)" for m, f in material_fractions.items()],
            autopct="%1.1f%%",
            startangle=90,
            colors=sns.color_palette("Set2", len(material_fractions)),
        )
        plt.title("Atmospheric Composition", fontsize=16, fontweight="bold")

        composition_path = os.path.join(args.output_dir, "atmospheric_composition.png")
        plt.savefig(composition_path, dpi=300, bbox_inches="tight")
        plt.close()
        print(f"Atmospheric composition chart saved to {composition_path}")

    print("Processing complete!")
    return 0


if __name__ == "__main__":
    exit(main())
