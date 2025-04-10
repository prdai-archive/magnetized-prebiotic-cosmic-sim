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

# Enhance visualization styling for premium plots
plt.style.use("seaborn-v0_8-darkgrid")
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 14,
        "axes.titlesize": 18,
        "axes.titleweight": "bold",
        "axes.labelsize": 16,
        "axes.labelweight": "medium",
        "legend.fontsize": 14,
        "xtick.labelsize": 12,
        "ytick.labelsize": 12,
        "lines.linewidth": 3,
        "grid.alpha": 0.5,
        "grid.linestyle": "--",
    }
)

# Set custom color palette
CUSTOM_PALETTE = ["#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6", "#1abc9c"]
sns.set_palette(CUSTOM_PALETTE)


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
    """Compare results from the two simulations with enhanced visualizations."""
    # Read data
    nofield_data = read_atchem2_output(nofield_file)
    withfield_data = read_atchem2_output(withfield_file)
    if nofield_data is None or withfield_data is None:
        print("Error reading one or both input files.")
        return False

    # Key species to compare
    
    key_species = ["CH4", "CO", "NO", "NO2", "O3", "OH", "HCN", "CH3O2"]

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # 1. Time evolution plots for each key species with enhanced styling
    for species in key_species:
        if species not in nofield_data.columns or species not in withfield_data.columns:
            print(f"Warning: Species {species} not found in output data.")
            continue

        fig, ax = plt.subplots(figsize=(12, 8))

        # Add shaded area for better visual appeal
        ax.fill_between(
            nofield_data["time_d"],
            nofield_data[species],
            alpha=0.2,
            color="#3498db",
        )
        ax.fill_between(
            withfield_data["time_d"],
            withfield_data[species],
            alpha=0.2,
            color="#e74c3c",
        )

        # Plot lines with enhanced styling
        ax.plot(
            nofield_data["time_d"],
            nofield_data[species],
            "-",
            linewidth=3.5,
            label="No Field",
            color="#3498db",
        )
        ax.plot(
            withfield_data["time_d"],
            withfield_data[species],
            "--",
            linewidth=3.5,
            label="With Field",
            color="#e74c3c",
        )

        # Add data points for emphasis
        ax.scatter(
            nofield_data["time_d"][::5],  # plot every 5th point
            nofield_data[species][::5],
            color="#3498db",
            s=50,
            alpha=0.7,
        )
        ax.scatter(
            withfield_data["time_d"][::5],  # plot every 5th point
            withfield_data[species][::5],
            color="#e74c3c",
            s=50,
            alpha=0.7,
        )

        ax.set_xlabel("Time (days)", fontsize=16)
        ax.set_ylabel(f"{species} Concentration (molecules/cm³)", fontsize=16)
        ax.set_title(f"Temporal Evolution of {species}", fontsize=20, fontweight="bold")

        # Add legend with custom styling
        legend = ax.legend(
            fontsize=14,
            frameon=True,
            fancybox=True,
            framealpha=0.8,
            facecolor="#f8f9fa",
            edgecolor="#d3d3d3",
        )

        # Use logarithmic y-scale if values span multiple orders of magnitude
        if (
            nofield_data[species].max() / max(nofield_data[species].min(), 1.0) > 1000
            or withfield_data[species].max() / max(withfield_data[species].min(), 1.0)
            > 1000
        ):
            ax.set_yscale("log")
            ax.yaxis.set_major_formatter(ScalarFormatter())

        # Add grid for better readability
        ax.grid(True, alpha=0.3, linestyle="--")

        # Calculate percentage increase at the end
        final_nofield = nofield_data[species].iloc[-1]
        final_withfield = withfield_data[species].iloc[-1]
        percent_increase = (
            ((final_withfield - final_nofield) / final_nofield * 100)
            if final_nofield > 0
            else 0
        )

        # Add annotation showing percent increase
        ax.annotate(
            f"Magnetic field effect: {percent_increase:.1f}%",
            xy=(0.98, 0.05),
            xycoords="axes fraction",
            fontsize=14,
            ha="right",
            bbox=dict(boxstyle="round,pad=0.3", fc="#f8f9fa", ec="#d3d3d3", alpha=0.8),
        )

        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, f"{species}_evolution.png"), dpi=300)
        plt.close()

    # 2. Enhanced bar chart comparing final concentrations of each species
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

    # Plot final concentrations with enhanced styling
    fig, ax = plt.subplots(figsize=(14, 10))
    x = np.arange(len(final_df))
    width = 0.35

    # Use more vibrant colors
    colors = ["#3498db", "#e74c3c"]

    # Add subtle shadow effect to bars
    for i, (width_offset, data_col, label, color) in enumerate(
        [
            (-width / 2, "nofield", "No Field", colors[0]),
            (width / 2, "withfield", "With Field", colors[1]),
        ]
    ):
        bars = ax.bar(
            x + width_offset,
            final_df[data_col],
            width,
            label=label,
            color=color,
            alpha=0.9,
            edgecolor="white",
            linewidth=1.5,
        )

        # Add data labels on top of bars
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height * 1.01,
                f"{height:.2e}",
                ha="center",
                va="bottom",
                fontsize=11,
                fontweight="bold",
                color="#333333",
            )

    # Set labels and title with enhanced styling
    ax.set_xlabel("Species", fontsize=16, fontweight="bold")
    ax.set_ylabel("Final Concentration (molecules/cm³)", fontsize=16, fontweight="bold")
    ax.set_title(
        "Comparison of Final Species Concentrations",
        fontsize=20,
        fontweight="bold",
        pad=20,
    )

    # Custom x-tick formatting
    ax.set_xticks(x)
    ax.set_xticklabels(final_df["species"], fontsize=14, fontweight="bold")

    # Create a visually appealing legend
    legend = ax.legend(
        fontsize=14,
        loc="upper right",
        frameon=True,
        fancybox=True,
        framealpha=0.8,
        facecolor="#f8f9fa",
        edgecolor="#d3d3d3",
    )

    # Add percentage difference labels with enhanced styling
    for i, row in final_df.iterrows():
        # Determine text color based on value (positive/negative)
        text_color = "#2ecc71" if row["percent_diff"] > 0 else "#e74c3c"

        ax.text(
            i,
            max(row["nofield"], row["withfield"]) * 1.15,
            f"{row['percent_diff']:+.1f}%",
            ha="center",
            va="bottom",
            fontsize=14,
            fontweight="bold",
            color=text_color,
            bbox=dict(boxstyle="round,pad=0.3", fc="#f8f9fa", ec="#d3d3d3", alpha=0.8),
        )

    # Add subtle horizontal grid lines
    ax.grid(axis="y", alpha=0.3, linestyle="--")

    # Set y-scale to log for better visualization of different magnitudes
    ax.set_yscale("log")

    # Add a light background color to highlight the comparison
    ax.set_facecolor("#f9f9f9")

    # Add a subtle border around the plot
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#d3d3d3")
        spine.set_linewidth(1)

    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, "final_concentrations.png"),
        dpi=300,
        bbox_inches="tight",
    )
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
