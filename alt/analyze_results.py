#!/usr/bin/env python3
"""
Analyze and visualize AtChem2 simulation results from the two cases:
1. No magnetic field
2. With magnetic field

This script compares the production of key prebiotic molecules like HCN, N2O,
and shows the temporal evolution and final yields.
"""

import argparse
import os
import numpy as np
import pandas as pd
import matplotlib

# Force matplotlib to use a non-interactive backend for reliable image generation
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
import seaborn as sns

# Set visual style for more appealing plots
sns.set_theme(style="whitegrid")
plt.rcParams.update({"font.size": 12})


def read_atchem2_output(filename):
    """Read AtChem2 output CSV file."""
    # AtChem2 outputs a CSV with time and species concentrations
    try:
        df = pd.read_csv(filename)
        # First column is typically time in seconds
        # Rename for clarity
        df.rename(columns={df.columns[0]: "time_s"}, inplace=True)

        # Convert time to hours and days for easier plotting
        df["time_h"] = df["time_s"] / 3600
        df["time_d"] = df["time_s"] / 86400

        return df
    except Exception as e:
        print(f"Error reading file {filename}: {e}")
        return None


def compare_results(nofield_file, withfield_file, output_dir):
    """Compare results from the two simulations."""
    # Read data
    nofield_data = read_atchem2_output(nofield_file)
    withfield_data = read_atchem2_output(withfield_file)

    if nofield_data is None or withfield_data is None:
        print("Error reading one or both input files.")
        return False

    # Key species to compare
    key_species = ["CH4", "CO", "NO", "NO2", "O3", "H2O", "HCN", "CH3O2"]

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # 1. Time evolution plots for each key species
    for species in key_species:
        if species not in nofield_data.columns or species not in withfield_data.columns:
            print(f"Warning: Species {species} not found in output data.")
            continue

        plt.figure(figsize=(10, 6))
        plt.plot(
            nofield_data["time_d"],
            nofield_data[species],
            "b-",
            linewidth=2.5,
            label="No Field",
        )
        plt.plot(
            withfield_data["time_d"],
            withfield_data[species],
            "r--",
            linewidth=2.5,
            label="With Field",
        )
        plt.xlabel("Time (days)", fontsize=14)
        plt.ylabel(f"{species} Concentration (molecules/cm³)", fontsize=14)
        plt.title(f"Temporal Evolution of {species}", fontsize=16, fontweight="bold")
        plt.legend(fontsize=12)
        plt.grid(True, alpha=0.3)

        # Use logarithmic y-scale if values span multiple orders of magnitude
        if (
            nofield_data[species].max() / max(nofield_data[species].min(), 1.0) > 1000
            or withfield_data[species].max() / max(withfield_data[species].min(), 1.0)
            > 1000
        ):
            plt.yscale("log")
            plt.gca().yaxis.set_major_formatter(ScalarFormatter())

        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, f"{species}_evolution.png"), dpi=300)
        plt.close()

    # 2. Bar chart comparing final concentrations of each species
    final_values = []
    for species in key_species:
        if species not in nofield_data.columns or species not in withfield_data.columns:
            continue

        nofield_final = nofield_data[species].iloc[-1]
        withfield_final = withfield_data[species].iloc[-1]

        # FIXED: Changed formula to show increases in yields with magnetic field as positive percentages
        percent_diff = (
            ((withfield_final - nofield_final) / nofield_final * 100)
            if nofield_final > 0
            else 0
        )

        final_values.append(
            {
                "species": species,
                "nofield": nofield_final,
                "withfield": withfield_final,
                "percent_diff": percent_diff,
            }
        )

    # Create DataFrame for easier plotting
    final_df = pd.DataFrame(final_values)

    # Plot final concentrations
    plt.figure(figsize=(12, 7))

    x = np.arange(len(final_df))
    width = 0.35

    # Use colorblind-friendly colors
    colors = sns.color_palette("colorblind", 2)

    plt.bar(
        x - width / 2,
        final_df["nofield"],
        width,
        label="No Field",
        color=colors[0],
        alpha=0.8,
    )
    plt.bar(
        x + width / 2,
        final_df["withfield"],
        width,
        label="With Field",
        color=colors[1],
        alpha=0.8,
    )

    plt.xlabel("Species", fontsize=14)
    plt.ylabel("Final Concentration (molecules/cm³)", fontsize=14)
    plt.title(
        "Comparison of Final Species Concentrations", fontsize=16, fontweight="bold"
    )
    plt.xticks(x, final_df["species"], fontsize=12)
    plt.legend(fontsize=12)

    # Add percentage difference labels
    for i, row in final_df.iterrows():
        plt.text(
            i,
            max(row["nofield"], row["withfield"]) * 1.05,
            f"{row['percent_diff']:.1f}%",
            ha="center",
            fontsize=12,
            fontweight="bold",
        )

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "final_concentrations.png"), dpi=300)
    plt.close()

    # 3. Save summary table
    summary = final_df[["species", "nofield", "withfield", "percent_diff"]]
    summary.columns = [
        "Species",
        "No Field (molec/cm³)",
        "With Field (molec/cm³)",
        "Magnetic Field Effect (%)",  # FIXED: Changed column header to be more descriptive
    ]
    summary.to_csv(os.path.join(output_dir, "summary.csv"), index=False)

    # Also create a text summary file
    with open(os.path.join(output_dir, "summary.txt"), "w") as f:
        f.write("Summary of Magnetic Field Effects on Prebiotic Chemistry\n")
        f.write("=====================================================\n\n")

        f.write(f"Simulation Time: {nofield_data['time_d'].max():.1f} days\n\n")

        f.write("Final Concentrations:\n")
        for _, row in summary.iterrows():
            f.write(
                f"{row['Species']:<6}: {row['No Field (molec/cm³)']:.2e} (No Field) vs {row['With Field (molec/cm³)']:.2e} (With Field) => {row['Magnetic Field Effect (%)']:+.1f}%\n"
            )

        # Find biggest difference
        max_diff_row = summary.loc[summary["Magnetic Field Effect (%)"].abs().idxmax()]
        f.write(
            f"\nThe largest effect was observed for {max_diff_row['Species']}: {max_diff_row['Magnetic Field Effect (%)']:+.1f}% with magnetic field\n"
        )

    print(f"Results analyzed and saved to {output_dir}")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Analyze and compare AtChem2 simulation results."
    )

    parser.add_argument(
        "--nofield", required=True, help="AtChem2 output CSV file for no-field case"
    )
    parser.add_argument(
        "--withfield", required=True, help="AtChem2 output CSV file for with-field case"
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="analysis_results",
        help="Directory to save analysis results",
    )

    args = parser.parse_args()

    # Compare results
    success = compare_results(args.nofield, args.withfield, args.output_dir)

    return 0 if success else 1


if __name__ == "__main__":
    exit(main())
