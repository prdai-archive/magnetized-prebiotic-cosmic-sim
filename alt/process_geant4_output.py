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
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patheffects as path_effects

# Set premium visualization styling
plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 12,
        "axes.titlesize": 16,
        "axes.titleweight": "bold",
        "axes.labelsize": 14,
        "axes.labelweight": "medium",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.major.size": 6,
        "ytick.major.size": 6,
        "lines.linewidth": 2.5,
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


def create_gradient_bar(ax, x, y, width=0.6, cmap="viridis_r"):
    """Create a bar chart with gradient coloring for each bar"""
    # Create the gradient colormap
    if isinstance(cmap, str):
        cmap = plt.cm.get_cmap(cmap)

    # Create bars with gradient
    for i, (xi, yi) in enumerate(zip(x, y)):
        # Get gradient colors for this bar
        grad_color = cmap(i / len(x))

        # Draw the bar with gradient fill
        bar = ax.bar(
            xi,
            yi,
            width=width,
            color=grad_color,
            edgecolor="white",
            linewidth=1.5,
            alpha=0.9,
        )

        # Add lighting effect with edge highlighting
        for rect in bar:
            # Highlight the top edge
            rect.set_path_effects(
                [
                    path_effects.Stroke(linewidth=2, foreground="white"),
                    path_effects.Normal(),
                ]
            )

    return bar


def add_value_labels(
    ax, bars, fontsize=10, fmt="{:.2e}", offset=0.05, weight="bold", color="#333333"
):
    """Add value labels above the bars with premium styling"""
    for bar in bars:
        height = bar.get_height()
        if height > 0:  # Only add labels to bars with positive height
            text = ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + (height * offset),
                fmt.format(height),
                ha="center",
                va="bottom",
                fontsize=fontsize,
                fontweight=weight,
                color=color,
                zorder=10,
            )
            # Add subtle text shadow for better readability
            text.set_path_effects(
                [path_effects.withStroke(linewidth=3, foreground="white")]
            )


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
        print("Generating premium visualizations...")
        # Create output directory if it doesn't exist
        os.makedirs(args.output_dir, exist_ok=True)

        # Set the figure style with a clean modern look
        with plt.style.context("seaborn-v0_8-whitegrid"):
            # Create figure with higher resolution
            fig = plt.figure(figsize=(14, 12), dpi=120)

            # Add a subtle background gradient
            gradient = np.linspace(0, 1, 2)
            gradient = np.vstack((gradient, gradient))
            extent = [0, 1, 0, 1]

            # Create custom background for the entire figure
            bg_ax = fig.add_axes([0, 0, 1, 1])
            bg_ax.imshow(
                gradient,
                cmap=LinearSegmentedColormap.from_list("", ["#f8f9fa", "#e9ecef"]),
                aspect="auto",
                extent=extent,
                alpha=0.7,
            )
            bg_ax.axis("off")

            # Title for the entire figure with premium styling
            fig.suptitle(
                "GEANT4 Ionization Analysis",
                fontsize=24,
                fontweight="bold",
                color="#1a237e",
                y=0.98,
            )

            # Subtitle with dataset info
            input_name = os.path.basename(args.input)
            fig.text(
                0.5,
                0.94,
                f"Dataset: {input_name}",
                fontsize=14,
                ha="center",
                color="#455a64",
                style="italic",
            )

            # Ionization altitude distribution
            ax1 = fig.add_subplot(2, 1, 1)

            # Create a gradient-based custom colormap for the altitude plot
            altitude_cmap = LinearSegmentedColormap.from_list("altitude", MODERN_BLUES)

            # Use the custom gradient bar function
            create_gradient_bar(
                ax1,
                data["altitude_km"],
                data["ionization_events"],
                cmap=altitude_cmap,
                width=0.7,
            )

            ax1.set_xlabel("Altitude (km)", fontsize=14, labelpad=10)
            ax1.set_ylabel("Ionization Events", fontsize=14, labelpad=10)
            ax1.set_title(
                "Ionization Altitude Distribution", fontsize=18, pad=20, color="#0d47a1"
            )

            # Add grid with custom styling
            ax1.grid(True, linestyle="--", alpha=0.5, color="#cccccc")

            # Improve tick appearance
            ax1.tick_params(axis="both", which="major", labelsize=12)
            if len(data["altitude_km"]) > 20:
                ax1.set_xticks(ax1.get_xticks()[::2])

            # Add altitude distribution curve
            smooth_data = np.convolve(
                data["ionization_events"], np.ones(3) / 3, mode="same"
            )
            ax1.plot(
                data["altitude_km"],
                smooth_data,
                color="#0d47a1",
                lw=3,
                alpha=0.7,
                zorder=10,
            )

            # Ionization rates by component with custom colors
            ax2 = fig.add_subplot(2, 1, 2)

            # Define material-specific colors for consistency with color theory
            material_colors = {
                "N2": "#3498db",  # Blue for nitrogen
                "CO2": "#27ae60",  # Green for carbon dioxide
                "CH4": "#e74c3c",  # Red for methane
            }

            # Create color palette based on materials
            bar_colors = [
                material_colors.get(mat, "#9b59b6") for mat in rates["material"]
            ]

            # Create premium bars with gradient effect
            bars = ax2.bar(
                rates["material"],
                rates["ionization_rate"],
                width=0.6,
                color=bar_colors,
                edgecolor="white",
                linewidth=1.5,
                zorder=3,
            )

            # Add nice shadow effect to bars
            for bar in bars:
                bar.set_path_effects(
                    [
                        path_effects.withSimplePatchShadow(
                            offset=(2, -2), shadow_rgbFace="gray", alpha=0.3
                        )
                    ]
                )

            # Add value labels with better formatting
            add_value_labels(ax2, bars, fontsize=12, fmt="{:.2e}", offset=0.05)

            # Additional styling
            ax2.set_xlabel("Atmospheric Component", fontsize=14, labelpad=10)
            ax2.set_ylabel("Ionization Rate (cm⁻³ s⁻¹)", fontsize=14, labelpad=10)
            ax2.set_title(
                "Ionization Rates by Atmospheric Component",
                fontsize=18,
                pad=20,
                color="#0d47a1",
            )

            # Add premium styling to ticks
            ax2.tick_params(axis="both", which="major", labelsize=12)
            ax2.grid(True, axis="y", linestyle="--", alpha=0.5, color="#cccccc")

            # Add an annotation box with simulation parameters
            sim_info = f"Simulation Parameters:\nProton Flux: {args.flux:.1e} protons/cm²/s\nTotal Events: {data['ionization_events'].sum():,}"

            # Create a text box for simulation parameters
            props = dict(
                boxstyle="round,pad=0.5",
                facecolor="#f0f0f0",
                alpha=0.8,
                edgecolor="#cccccc",
            )
            fig.text(
                0.75,
                0.03,
                sim_info,
                transform=fig.transFigure,
                fontsize=12,
                verticalalignment="bottom",
                horizontalalignment="left",
                bbox=props,
            )

            # Add logo/watermark
            fig.text(
                0.02,
                0.02,
                "MAGNETIZED PREBIOTIC\nCOSMIC SIMULATION",
                fontsize=10,
                color="#666666",
                weight="bold",
                transform=fig.transFigure,
                ha="left",
                va="bottom",
            )

            plt.tight_layout(rect=[0, 0.05, 1, 0.92])

            # Save figure with high quality
            figure_path = os.path.join(args.output_dir, "ionization_analysis.png")
            plt.savefig(figure_path, dpi=300, bbox_inches="tight", facecolor="white")

            # If output_dir is not the current directory, also save to current directory
            if args.output_dir != "." and args.output_dir != os.getcwd():
                plt.savefig(
                    "ionization_analysis.png",
                    dpi=300,
                    bbox_inches="tight",
                    facecolor="white",
                )

            plt.close()
            print(f"High-quality plots saved to {figure_path}")

            # Create a premium pie chart showing the material fractions
            plt.figure(figsize=(10, 8), dpi=120)

            # Create a background with light gradient
            gradient = np.linspace(0, 1, 2)
            gradient = np.vstack((gradient, gradient))
            plt.imshow(
                gradient,
                cmap=LinearSegmentedColormap.from_list("", ["#f8f9fa", "#e9ecef"]),
                aspect="auto",
                extent=[0, 1, 0, 1],
                alpha=0.7,
            )

            # Enhanced pie chart with premium styling
            pie_colors = [
                material_colors.get(m, "#9b59b6") for m in material_fractions.keys()
            ]
            wedges, texts, autotexts = plt.pie(
                material_fractions.values(),
                labels=[f"{m}" for m in material_fractions.keys()],
                autopct="%1.1f%%",
                startangle=90,
                colors=pie_colors,
                wedgeprops={
                    "width": 0.5,
                    "edgecolor": "white",
                    "linewidth": 2,
                    "antialiased": True,
                    "shadow": True,
                },
                textprops={"fontsize": 14, "fontweight": "bold"},
                explode=[0.05] * len(material_fractions),
                pctdistance=0.8,
            )

            # Enhance text appearance
            for autotext in autotexts:
                autotext.set_color("white")
                autotext.set_fontweight("bold")
                autotext.set_path_effects(
                    [
                        path_effects.withStroke(
                            linewidth=3, foreground="black", alpha=0.6
                        )
                    ]
                )

            # Add outer ring with chemical formulas
            for i, (key, _) in enumerate(material_fractions.items()):
                angle = (wedges[i].theta1 + wedges[i].theta2) / 2
                radius = 1.15
                x = radius * np.cos(np.deg2rad(angle))
                y = radius * np.sin(np.deg2rad(angle))

                # Add chemical formula with styling
                plt.annotate(
                    f"{key} ({material_fractions[key] * 100:.1f}%)",
                    xy=(x, y),
                    xytext=(x * 1.2, y * 1.2),
                    fontsize=14,
                    ha="center",
                    va="center",
                    bbox=dict(
                        boxstyle="round,pad=0.3", fc="#f8f9fa", ec=pie_colors[i], lw=2
                    ),
                )

            # Add center hole for donut chart effect
            centre_circle = plt.Circle((0, 0), 0.3, fc="white", edgecolor="#cccccc")
            fig = plt.gcf()
            fig.gca().add_artist(centre_circle)

            # Add title with premium styling
            plt.title(
                "Atmospheric Composition",
                fontsize=22,
                fontweight="bold",
                color="#0d47a1",
                pad=20,
            )

            # Add simulation info
            plt.annotate(
                f"Proton Flux: {args.flux:.1e} protons/cm²/s",
                xy=(0.5, -0.1),
                xycoords="axes fraction",
                fontsize=12,
                ha="center",
                bbox=dict(
                    boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.8
                ),
            )

            plt.axis(
                "equal"
            )  # Equal aspect ratio ensures that pie is drawn as a circle
            plt.tight_layout()
            plt.axis("off")

            # Save the pie chart
            composition_path = os.path.join(
                args.output_dir, "atmospheric_composition.png"
            )
            plt.savefig(
                composition_path, dpi=300, bbox_inches="tight", facecolor="white"
            )
            plt.close()
            print(f"Premium atmospheric composition chart saved to {composition_path}")

    print("Processing complete!")
    return 0


if __name__ == "__main__":
    exit(main())
