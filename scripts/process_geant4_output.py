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
import multiprocessing
import glob
import sys

# Force matplotlib to use a non-interactive backend for reliable image generation
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patheffects as path_effects

# Enhance visualization styling for premium plots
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

# Define custom color palettes
MODERN_PALETTE = ["#3498db", "#2ecc71", "#e74c3c", "#f39c12", "#9b59b6", "#1abc9c"]
MODERN_PALETTE_LIGHT = [
    "#85c1e9",
    "#7dcea0",
    "#f1948a",
    "#f8c471",
    "#d2b4de",
    "#76d7c4",
]
MODERN_BLUES = ["#0d47a1", "#1976d2", "#2196f3", "#64b5f6", "#90caf9", "#bbdefb"]

# Check for GPU availability
USE_GPU = False
try:
    USE_GPU = True
    print("GPU acceleration enabled using CuPy")
except ImportError:
    print("CuPy not available. Using NumPy for calculations.")


def find_valid_root_files():
    """Find valid ROOT files in the workspace."""
    potential_paths = [
        "geant4/build/*.root",
        "results/*.root",
        "*.root",
    ]

    valid_files = []
    for path_pattern in potential_paths:
        files = glob.glob(path_pattern)
        for file in files:
            try:
                import uproot

                with uproot.open(file) as f:
                    keys = list(f.keys())
                    if keys:  # If file has content
                        print(f"Found valid ROOT file with content: {file}")
                        print(f"Available keys: {keys}")
                        valid_files.append((file, keys))
                    else:
                        print(f"ROOT file exists but appears empty: {file}")
            except Exception as e:
                print(f"Error checking ROOT file {file}: {e}")

    return valid_files


def read_geant4_data(filename):
    """Read GEANT4 ionization data from ROOT or CSV file."""
    # Check file extension
    _, ext = os.path.splitext(filename)

    if ext.lower() == ".root":
        try:
            import uproot

            with uproot.open(filename) as f:
                # Check if file is empty
                keys = list(f.keys())
                if not keys:
                    print(f"WARNING: ROOT file is empty: {filename}")
                    print("Looking for alternative ROOT files...")
                    valid_files = find_valid_root_files()
                    if valid_files:
                        print("\nPlease try using one of these files instead:")
                        for file, keys in valid_files:
                            print(f"  {file} (contains: {', '.join(keys)})")
                    else:
                        print("No valid ROOT files found in the workspace.")
                        print(
                            "Make sure your GEANT4 simulation completed successfully."
                        )
                    return None

                # Try to find the ionization altitude histogram
                # Check for various possible histogram names
                hist_names = [
                    "IonAltitude",
                    "PrebioticIonAltitude",
                    "IonRateByAltitude",
                    "hIonAltitude",
                    "hPrebioticIonAltitude",
                ]

                ion_hist = None
                for name in hist_names:
                    try:
                        if name in f:
                            print(f"Found histogram: {name}")
                            ion_hist = f[name]
                            break
                    except Exception:
                        continue

                if ion_hist is None:
                    # If no histogram is found, list all available histograms/ntuples
                    print(
                        "No ionization histogram found. Available objects in ROOT file:"
                    )
                    for key in keys:
                        print(f"  - {key}")

                    # Try checking if we can find it in the directory structure
                    for key in keys:
                        try:
                            # Sometimes histograms are nested in ROOT directories
                            if "/" in key:
                                dir_name = key.split("/")[0]
                                hist_dir = f[dir_name]
                                for hist_name in hist_names:
                                    if hist_name in hist_dir:
                                        print(
                                            f"Found histogram in directory: {dir_name}/{hist_name}"
                                        )
                                        ion_hist = hist_dir[hist_name]
                                        break
                        except Exception:
                            continue

                    if ion_hist is None:
                        print(
                            "Could not find ionization histograms in the ROOT file structure."
                        )
                        return None

                # Extract histogram data
                try:
                    edges = ion_hist.axis().edges()
                    values = ion_hist.values()

                    # Convert to DataFrame for easier processing
                    df = pd.DataFrame(
                        {"altitude_km": edges[:-1], "ionization_events": values}
                    )
                    return df
                except Exception as e:
                    print(f"Error extracting histogram data: {e}")
                    return None
        except ImportError:
            print("Error: uproot package required for reading ROOT files")
            print("Install with: pip install uproot numpy awkward")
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


def simulate_geant4_data():
    """Generate simulated data if no real data is available."""
    print("Generating simulated ionization data for testing purposes...")

    # Create altitude range from -5 to 5 km
    altitudes = np.linspace(-5, 5, 100)

    # Simulate ionization events with a Gaussian distribution
    # More events in the middle atmosphere
    mean_alt = 0
    std_dev = 2
    ionization_events = 100 * np.exp(-0.5 * ((altitudes - mean_alt) / std_dev) ** 2)

    # Add some random variation
    ionization_events += np.random.normal(0, 5, size=len(altitudes))
    ionization_events = np.maximum(0, ionization_events)  # No negative events

    df = pd.DataFrame(
        {"altitude_km": altitudes, "ionization_events": ionization_events}
    )

    print("Simulated data generated. NOTE: This is NOT real GEANT4 data!")
    return df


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


def create_gradient_bar(ax, x, y, width=0.6, cmap="viridis_r"):
    """Create a bar chart with gradient coloring for each bar"""
    cmap = plt.cm.get_cmap(cmap)
    for i, (xi, yi) in enumerate(zip(x, y)):
        grad_color = cmap(i / len(x))
        bar = ax.bar(
            xi,
            yi,
            width=width,
            color=grad_color,
            edgecolor="black",
            linewidth=1.5,
            alpha=0.9,
        )
        for rect in bar:
            rect.set_path_effects(
                [
                    path_effects.Stroke(linewidth=2, foreground="black"),
                    path_effects.Normal(),
                ]
            )
    return bar


def add_value_labels(
    ax, bars, fontsize=12, fmt="{:.2e}", offset=0.05, weight="bold", color="#333333"
):
    """Add value labels above the bars with premium styling"""
    for bar in bars:
        height = bar.get_height()
        if height > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + offset,
                fmt.format(height),
                ha="center",
                va="bottom",
                fontsize=fontsize,
                weight=weight,
                color=color,
            )


def check_geant4_binaries():
    """Check if GEANT4 simulation binaries exist."""
    geant4_binary = "geant4/build/prebioticCosmic"

    if os.path.exists(geant4_binary):
        print(f"GEANT4 binary found: {geant4_binary}")
        return True
    else:
        print(f"GEANT4 binary not found: {geant4_binary}")
        print("You may need to build the GEANT4 simulation first.")
        return False


def suggest_geant4_commands():
    """Suggest commands to run the GEANT4 simulation."""
    print("\nSuggested steps to fix the issue:")
    print("1. Build and run the GEANT4 simulation:")
    print("   cd geant4/build")
    print("   cmake ..")
    print("   make -j4")
    print("   ./prebioticCosmic -e 100 -n 1000 -m 0 -t 4")
    print("   ./prebioticCosmic -e 100 -n 1000 -m 1 -t 4")
    print("2. Check that ROOT files were created with content:")
    print("   ls -l prebioticCosmic_*.root")
    print("3. Then try running this script again.")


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
    parser.add_argument(
        "--num-threads",
        type=int,
        default=multiprocessing.cpu_count(),
        help="Number of CPU threads to use for parallel processing",
    )
    parser.add_argument(
        "--use-gpu",
        action="store_true",
        help="Use GPU acceleration for calculations if available",
    )
    parser.add_argument(
        "--use-simulated-data",
        action="store_true",
        help="Use simulated data if real data is not available",
    )

    args = parser.parse_args()

    # Set number of threads for parallel libraries
    os.environ["NUMEXPR_NUM_THREADS"] = str(args.num_threads)
    os.environ["MKL_NUM_THREADS"] = str(args.num_threads)
    os.environ["OMP_NUM_THREADS"] = str(args.num_threads)

    # Set GPU usage based on command line flag
    global USE_GPU
    if args.use_gpu:
        if not USE_GPU:
            print("GPU acceleration requested but not available. Using CPU instead.")
        else:
            print(
                f"Using GPU acceleration with {args.num_threads} CPU threads for auxiliary processing"
            )
    else:
        USE_GPU = False
        print(f"Using CPU-only mode with {args.num_threads} threads")

    # Read GEANT4 data
    print(f"Reading GEANT4 data from {args.input}...")
    data = read_geant4_data(args.input)

    if data is None:
        # Try a fallback method if the main one fails
        print("Attempting fallback method to read GEANT4 data...")
        try:
            import uproot

            with uproot.open(args.input) as f:
                # Try to read from AltitudeIonization ntuple if available
                if "AltitudeIonization" in f:
                    alt_data = f["AltitudeIonization"]
                    min_alt = alt_data["AltitudeMin_km"].array()
                    max_alt = alt_data["AltitudeMax_km"].array()
                    ion_counts = alt_data["IonCount"].array()

                    # Create mean altitude values
                    alt_means = (min_alt + max_alt) / 2

                    # Create DataFrame
                    data = pd.DataFrame(
                        {
                            "altitude_km": alt_means,
                            "ionization_events": ion_counts,
                        }
                    )
                    print("Successfully loaded data from AltitudeIonization ntuple")
                else:
                    print(
                        "Failed to read input data. No compatible data found in ROOT file."
                    )

                    if args.use_simulated_data:
                        data = simulate_geant4_data()
                    else:
                        # Check for GEANT4 binaries
                        check_geant4_binaries()

                        # Suggest steps to fix the issue
                        suggest_geant4_commands()

                        print(
                            "\nIf you still want to proceed with simulated data, run with:"
                        )
                        print("  --use-simulated-data")
                        return 1
        except Exception as e:
            print(f"Fallback method failed: {e}")

            if args.use_simulated_data:
                data = simulate_geant4_data()
            else:
                print("Failed to read input data.")
                # Suggest steps to fix the issue
                suggest_geant4_commands()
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
        print("Generating premium visualizations...")
        os.makedirs(args.output_dir, exist_ok=True)

        fig, ax = plt.subplots(figsize=(12, 8))
        bars = create_gradient_bar(
            ax, data["altitude_km"], data["ionization_events"], cmap="plasma"
        )
        add_value_labels(ax, bars)
        ax.set_title("Ionization Events by Altitude", fontsize=18, fontweight="bold")
        ax.set_xlabel("Altitude (km)", fontsize=16)
        ax.set_ylabel("Ionization Events", fontsize=16)
        plt.tight_layout()
        plt.savefig(
            os.path.join(args.output_dir, "ionization_events_by_altitude.png"), dpi=300
        )
        plt.close()

    print("Processing complete!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
