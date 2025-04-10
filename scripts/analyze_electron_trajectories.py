#!/usr/bin/env python3
"""
Analyze electron trajectories and end positions from GEANT4 simulations.
This script compares electron distributions with and without magnetic field,
and correlates these with ionization patterns in the atmosphere.
"""

import argparse
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as colors
import uproot
import awkward as ak
import multiprocessing
from concurrent.futures import ThreadPoolExecutor
from scipy import stats

# Check if GPU acceleration is available
USE_GPU = False
try:
    import cupy as cp

    USE_GPU = True
    print("GPU acceleration enabled using CuPy")
except ImportError:
    print("CuPy not available. Using NumPy on CPU")


def read_electron_data(filename):
    """
    Read electron trajectory data from ROOT file output by GEANT4.
    Parameters:
    -----------
    filename : str
        Path to ROOT file containing electron data
    Returns:
    --------
    dict: Dictionary with electron position data
    """
    try:
        with uproot.open(filename) as file:
            # Extract electron end position data
            # These keys may need to be adjusted based on actual ROOT file structure
            if "Electrons" in file:
                tree = file["Electrons"]
                # Extract end positions (last recorded position for each electron)
                end_x = ak.to_numpy(tree["endX"].array())
                end_y = ak.to_numpy(tree["endY"].array())
                end_z = ak.to_numpy(tree["endZ"].array())  # altitude
                # Extract initial positions if available
                init_x = ak.to_numpy(tree["initX"].array()) if "initX" in tree else None
                init_y = ak.to_numpy(tree["initY"].array()) if "initY" in tree else None
                init_z = ak.to_numpy(tree["initZ"].array()) if "initZ" in tree else None
                # Extract energy if available
                energy = (
                    ak.to_numpy(tree["energy"].array()) if "energy" in tree else None
                )
                return {
                    "end_x": end_x,
                    "end_y": end_y,
                    "end_z": end_z,
                    "init_x": init_x,
                    "init_y": init_y,
                    "init_z": init_z,
                    "energy": energy,
                }
            else:
                # Fallback to CSV format if ROOT structure doesn't match
                print(f"Warning: Could not find Electrons tree in {filename}")
                print("Available trees:", list(file.keys()))
                return None
    except Exception as e:
        print(f"Error reading electron data from {filename}: {e}")
        return None


def read_electron_data_csv(filename):
    """
    Fallback function to read electron data from CSV if ROOT file is not available.
    Parameters:
    -----------
    filename : str
        Path to CSV file containing electron data
    Returns:
    --------
    dict: Dictionary with electron position data
    """
    try:
        df = pd.read_csv(filename)
        required_columns = ["end_x", "end_y", "end_z"]
        if all(col in df.columns for col in required_columns):
            data = {
                "end_x": df["final_x"].values,
                "end_y": df["end_y"].values,
                "end_z": df["end_z"].values,
                "init_x": df["init_x"].values,
                "init_y": df["init_y"].values,
                "init_z": df["init_z"].values,
            }
            # Add optional columns if available
            if (
                "init_x" in df.columns
                and "init_y" in df.columns
                and "init_z" in df.columns
            ):
                data["init_x"] = df["init_x"].values
                data["init_y"] = df["init_y"].values
                data["init_z"] = df["init_z"].values
            if "energy" in df.columns:
                data["energy"] = df["energy"].values
            return data
        else:
            print(f"Error: CSV file {filename} does not contain required columns")
            return None
    except Exception as e:
        print(f"Error reading electron data from CSV {filename}: {e}")
        return None


def calculate_displacement_statistics(data):
    """
    Calculate statistics about electron displacements.
    Parameters:
    -----------
    data : dict
        Dictionary with electron position data
    Returns:
    --------
    dict: Dictionary with displacement statistics
    """
    if data is None:
        return None

    stats_dict = {}

    # Use GPU if available for calculations
    if USE_GPU:
        # Move data to GPU
        gpu_end_x = cp.array(data["end_x"])
        gpu_end_y = cp.array(data["end_y"])
        gpu_end_z = cp.array(data["end_z"])

        # Calculate radial displacement from beam axis (x=0, y=0)
        if "end_x" in data and "end_y" in data:
            radial_displacement = cp.sqrt(gpu_end_x**2 + gpu_end_y**2)
            stats_dict["radial_displacement"] = {
                "mean": float(cp.mean(radial_displacement)),
                "median": float(cp.median(radial_displacement)),
                "std": float(cp.std(radial_displacement)),
                "max": float(cp.max(radial_displacement)),
                "min": float(cp.min(radial_displacement)),
            }

        # Calculate vertical displacement if initial z is available
        if "init_z" in data and data["init_z"] is not None:
            gpu_init_z = cp.array(data["init_z"])
            vertical_displacement = gpu_end_z - gpu_init_z
            stats_dict["vertical_displacement"] = {
                "mean": float(cp.mean(vertical_displacement)),
                "median": float(cp.median(vertical_displacement)),
                "std": float(cp.std(vertical_displacement)),
                "max": float(cp.max(vertical_displacement)),
                "min": float(cp.min(vertical_displacement)),
                "upward_fraction": float(cp.sum(vertical_displacement > 0))
                / len(vertical_displacement),
            }

        # Calculate overall displacement if all initial positions available
        if all(
            key in data and data[key] is not None
            for key in ["init_x", "init_y", "init_z"]
        ):
            gpu_init_x = cp.array(data["init_x"])
            gpu_init_y = cp.array(data["init_y"])
            total_displacement = cp.sqrt(
                (gpu_end_x - gpu_init_x) ** 2
                + (gpu_end_y - gpu_init_y) ** 2
                + (gpu_end_z - gpu_init_z) ** 2
            )
            stats_dict["total_displacement"] = {
                "mean": float(cp.mean(total_displacement)),
                "median": float(cp.median(total_displacement)),
                "std": float(cp.std(total_displacement)),
                "max": float(cp.max(total_displacement)),
                "min": float(cp.min(total_displacement)),
            }
    else:
        # CPU implementation (original code)
        # Calculate radial displacement from beam axis (x=0, y=0)
        if "end_x" in data and "end_y" in data:
            radial_displacement = np.sqrt(data["end_x"] ** 2 + data["end_y"] ** 2)
            stats_dict["radial_displacement"] = {
                "mean": np.mean(radial_displacement),
                "median": np.median(radial_displacement),
                "std": np.std(radial_displacement),
                "max": np.max(radial_displacement),
                "min": np.min(radial_displacement),
            }

        # Calculate vertical displacement if initial z is available
        if "end_z" in data and "init_z" in data and data["init_z"] is not None:
            vertical_displacement = data["end_z"] - data["init_z"]
            stats_dict["vertical_displacement"] = {
                "mean": np.mean(vertical_displacement),
                "median": np.median(vertical_displacement),
                "std": np.std(vertical_displacement),
                "max": np.max(vertical_displacement),
                "min": np.min(vertical_displacement),
                "upward_fraction": np.sum(vertical_displacement > 0)
                / len(vertical_displacement),
            }

        # Calculate overall displacement if all initial positions available
        if all(
            key in data and data[key] is not None
            for key in ["init_x", "init_y", "init_z"]
        ):
            total_displacement = np.sqrt(
                (data["end_x"] - data["init_x"]) ** 2
                + (data["end_y"] - data["init_y"]) ** 2
                + (data["end_z"] - data["init_z"]) ** 2
            )
            stats_dict["total_displacement"] = {
                "mean": np.mean(total_displacement),
                "median": np.median(total_displacement),
                "std": np.std(total_displacement),
                "max": np.max(total_displacement),
                "min": np.min(total_displacement),
            }

    return stats_dict


def read_ionization_data(filename):
    """
    Read ionization data from Geant4 output.
    Parameters:
    -----------
    filename : str
        Path to file containing ionization data
    Returns:
    --------
    DataFrame with ionization data
    """
    try:
        _, ext = os.path.splitext(filename)
        if ext.lower() == ".root":
            with uproot.open(filename) as f:
                # Assuming ionization data is stored in a histogram
                if "IonizationDepth" in f:
                    hist = f["IonizationDepth"]
                    edges = hist.axis().edges()
                    values = hist.values()
                    df = pd.DataFrame({"depth": edges[:-1], "ionization": values})
                    return df
                elif "IonizationData" in f:
                    # Alternative: data stored in a tree/ntuple
                    tree = f["IonizationData"]
                    x = ak.to_numpy(tree["x"].array())
                    y = ak.to_numpy(tree["y"].array())
                    z = ak.to_numpy(tree["z"].array())
                    energy = ak.to_numpy(tree["energy"].array())

                    # Bin ionization by depth (z) - use GPU if available
                    if USE_GPU:
                        z_gpu = cp.array(z)
                        energy_gpu = cp.array(energy)
                        hist, edges = cp.histogram(z_gpu, bins=50, weights=energy_gpu)
                        hist = cp.asnumpy(hist)
                        edges = cp.asnumpy(edges)
                    else:
                        hist, edges = np.histogram(z, bins=50, weights=energy)

                    centers = (edges[:-1] + edges[1:]) / 2
                    df = pd.DataFrame({"depth": centers, "ionization": hist})
                    return df
                else:
                    print(f"Warning: Could not find ionization data in {filename}")
                    print("Available objects:", list(f.keys()))
                    return None
        elif ext.lower() == ".csv":
            df = pd.read_csv(filename)
            return df
        else:
            print(f"Error: Unsupported file format: {ext}")
            return None
    except Exception as e:
        print(f"Error reading ionization data from {filename}: {e}")
        return None


# Enhance visualization styling for premium plots
plt.style.use("seaborn-darkgrid")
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

# Enhanced colormap for electron trajectory visualization
from matplotlib.colors import LinearSegmentedColormap

ELECTRON_CMAP = LinearSegmentedColormap.from_list(
    "electron_cmap", ["#030f4c", "#3b83bd", "#ffffbf", "#d73027", "#a50026"], N=256
)


def plot_electron_end_positions(
    nofield_data, withfield_data, output_dir, plot_format="png"
):
    """
    Plot electron end positions with and without magnetic field.
    Parameters:
    -----------
    nofield_data : dict
        Electron data without magnetic field
    withfield_data : dict
        Electron data with magnetic field
    output_dir : str
        Directory to save output plots
    plot_format : str
        Format for output plots (png, pdf, etc.)
    """
    if nofield_data is None or withfield_data is None:
        print("Cannot plot electron end positions: Missing data")
        return

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Prepare data - move to GPU if available
    if USE_GPU:
        # If using GPU, convert data to cupy arrays
        end_x_nofield = cp.array(nofield_data["end_x"])
        end_y_nofield = cp.array(nofield_data["end_y"])
        end_z_nofield = cp.array(nofield_data["end_z"])

        end_x_withfield = cp.array(withfield_data["end_x"])
        end_y_withfield = cp.array(withfield_data["end_y"])
        end_z_withfield = cp.array(withfield_data["end_z"])

        # Calculate radial distance on GPU
        r_nofield = cp.sqrt(end_x_nofield**2 + end_y_nofield**2)
        r_withfield = cp.sqrt(end_x_withfield**2 + end_y_withfield**2)

        # Move back to CPU for plotting
        r_nofield = cp.asnumpy(r_nofield)
        r_withfield = cp.asnumpy(r_withfield)

        # Also move the position data back to CPU
        end_x_nofield = cp.asnumpy(end_x_nofield)
        end_y_nofield = cp.asnumpy(end_y_nofield)
        end_z_nofield = cp.asnumpy(end_z_nofield)

        end_x_withfield = cp.asnumpy(end_x_withfield)
        end_y_withfield = cp.asnumpy(end_y_withfield)
        end_z_withfield = cp.asnumpy(end_z_withfield)
    else:
        # Use numpy directly
        r_nofield = np.sqrt(nofield_data["end_x"] ** 2 + nofield_data["end_y"] ** 2)
        r_withfield = np.sqrt(
            withfield_data["end_x"] ** 2 + withfield_data["end_y"] ** 2
        )

        # Extract position data
        end_x_nofield = nofield_data["end_x"]
        end_y_nofield = nofield_data["end_y"]
        end_z_nofield = nofield_data["end_z"]

        end_x_withfield = withfield_data["end_x"]
        end_y_withfield = withfield_data["end_y"]
        end_z_withfield = withfield_data["end_z"]

    # Create a Figure with 4 subplots arranged in a 2x2 grid
    fig = plt.figure(figsize=(18, 16))

    # 3D scatter plot of end positions - No Field
    ax1 = fig.add_subplot(221, projection="3d")
    scatter1 = ax1.scatter(
        end_x_nofield,
        end_y_nofield,
        end_z_nofield,
        c=r_nofield,  # Color by radial distance
        cmap="plasma",
        alpha=0.7,
        s=15,
    )
    ax1.set_xlabel("X (mm)", fontsize=14)
    ax1.set_ylabel("Y (mm)", fontsize=14)
    ax1.set_zlabel("Z (Altitude, mm)", fontsize=14)
    ax1.set_title(
        "Electron End Positions - No Magnetic Field", fontsize=16, fontweight="bold"
    )
    ax1.set_facecolor("#f5f5f5")
    # Add colorbar for the scatter plot
    cbar1 = plt.colorbar(scatter1, ax=ax1, pad=0.1)
    cbar1.set_label("Radial Distance (mm)", fontsize=12)

    # 3D scatter plot of end positions - With Field
    ax2 = fig.add_subplot(222, projection="3d")
    scatter2 = ax2.scatter(
        end_x_withfield,
        end_y_withfield,
        end_z_withfield,
        c=r_withfield,  # Color by radial distance
        cmap="plasma",
        alpha=0.7,
        s=15,
    )
    ax2.set_xlabel("X (mm)", fontsize=14)
    ax2.set_ylabel("Y (mm)", fontsize=14)
    ax2.set_zlabel("Z (Altitude, mm)", fontsize=14)
    ax2.set_title(
        "Electron End Positions - With Magnetic Field", fontsize=16, fontweight="bold"
    )
    ax2.set_facecolor("#f5f5f5")
    # Add colorbar for the scatter plot
    cbar2 = plt.colorbar(scatter2, ax=ax2, pad=0.1)
    cbar2.set_label("Radial Distance (mm)", fontsize=12)

    # 2D hexbin of radial distribution vs altitude - No Field
    ax3 = fig.add_subplot(223)
    h_nofield = ax3.hexbin(
        r_nofield,
        end_z_nofield,
        bins="log",
        gridsize=50,
        cmap=ELECTRON_CMAP,
        mincnt=1,
    )
    cbar3 = plt.colorbar(h_nofield, ax=ax3)
    cbar3.set_label("Log10(Count)", fontsize=12)
    ax3.set_xlabel("Radial Distance from Axis (mm)", fontsize=14)
    ax3.set_ylabel("Altitude (mm)", fontsize=14)
    ax3.set_title(
        "Radial Distribution vs Altitude - No Field", fontsize=16, fontweight="bold"
    )
    ax3.grid(True, alpha=0.3, linestyle="--")

    # 2D hexbin of radial distribution vs altitude - With Field
    ax4 = fig.add_subplot(224)
    h_withfield = ax4.hexbin(
        r_withfield,
        end_z_withfield,
        bins="log",
        gridsize=50,
        cmap=ELECTRON_CMAP,
        mincnt=1,
    )
    cbar4 = plt.colorbar(h_withfield, ax=ax4)
    cbar4.set_label("Log10(Count)", fontsize=12)
    ax4.set_xlabel("Radial Distance from Axis (mm)", fontsize=14)
    ax4.set_ylabel("Altitude (mm)", fontsize=14)
    ax4.set_title(
        "Radial Distribution vs Altitude - With Field", fontsize=16, fontweight="bold"
    )
    ax4.grid(True, alpha=0.3, linestyle="--")

    # Add a title for the entire figure
    fig.suptitle(
        "Electron End Position Analysis: Impact of Magnetic Field",
        fontsize=22,
        fontweight="bold",
        y=0.98,
    )

    # Adjust layout
    plt.tight_layout(rect=[0, 0, 1, 0.96])  # Make room for the suptitle

    # Save the figure
    plt.savefig(
        os.path.join(output_dir, f"electron_end_positions_comparison.{plot_format}"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close(fig)

    # Create additional visualizations

    # 1. Radial distribution comparison as a histogram
    fig, ax = plt.subplots(figsize=(12, 8))
    # Calculate bin edges that cover both datasets
    r_max = max(np.max(r_nofield), np.max(r_withfield))
    bins = np.linspace(0, r_max, 100)

    # Plot histograms with enhanced styling
    ax.hist(
        r_nofield,
        bins=bins,
        alpha=0.7,
        label="No Field",
        density=True,
        color="#3498db",
        edgecolor="white",
        linewidth=1.2,
    )
    ax.hist(
        r_withfield,
        bins=bins,
        alpha=0.7,
        label="With Field",
        density=True,
        color="#e74c3c",
        edgecolor="white",
        linewidth=1.2,
    )

    # Add vertical lines for mean radial distances
    mean_r_nofield = np.mean(r_nofield)
    mean_r_withfield = np.mean(r_withfield)

    ax.axvline(
        mean_r_nofield,
        color="#3498db",
        linestyle="--",
        linewidth=2,
        label=f"Mean (No Field): {mean_r_nofield:.2f} mm",
    )
    ax.axvline(
        mean_r_withfield,
        color="#e74c3c",
        linestyle="--",
        linewidth=2,
        label=f"Mean (With Field): {mean_r_withfield:.2f} mm",
    )

    # Calculate the confinement factor
    confinement_factor = np.percentile(r_nofield, 95) / np.percentile(r_withfield, 95)

    # Add annotation with confinement factor
    ax.annotate(
        f"Confinement Factor: {confinement_factor:.2f}x",
        xy=(0.98, 0.95),
        xycoords="axes fraction",
        ha="right",
        va="top",
        fontsize=14,
        bbox=dict(boxstyle="round,pad=0.4", fc="#f8f9fa", ec="#d3d3d3", alpha=0.9),
    )

    ax.set_xlabel("Radial Distance from Beam Axis (mm)", fontsize=16)
    ax.set_ylabel("Normalized Frequency", fontsize=16)
    ax.set_title("Radial Distribution Comparison", fontsize=20, fontweight="bold")

    # Create a custom legend with enhanced styling
    legend = ax.legend(
        fontsize=14, frameon=True, fancybox=True, framealpha=0.9, loc="upper right"
    )
    legend.get_frame().set_facecolor("#f8f9fa")
    legend.get_frame().set_edgecolor("#d3d3d3")

    # Add grid for better readability
    ax.grid(True, alpha=0.3, linestyle="--")

    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"radial_distribution_histogram.{plot_format}"),
        dpi=300,
    )
    plt.close(fig)

    # 2. Altitude distribution comparison
    fig, ax = plt.subplots(figsize=(12, 8))

    # Calculate bin edges that cover both datasets
    z_min = min(np.min(end_z_nofield), np.min(end_z_withfield))
    z_max = max(np.max(end_z_nofield), np.max(end_z_withfield))
    z_bins = np.linspace(z_min, z_max, 100)

    # Plot histograms with enhanced styling
    ax.hist(
        end_z_nofield,
        bins=z_bins,
        alpha=0.7,
        label="No Field",
        density=True,
        color="#3498db",
        edgecolor="white",
        linewidth=1.2,
    )
    ax.hist(
        end_z_withfield,
        bins=z_bins,
        alpha=0.7,
        label="With Field",
        density=True,
        color="#e74c3c",
        edgecolor="white",
        linewidth=1.2,
    )

    # Add vertical lines for mean altitudes
    mean_z_nofield = np.mean(end_z_nofield)
    mean_z_withfield = np.mean(end_z_withfield)

    ax.axvline(
        mean_z_nofield,
        color="#3498db",
        linestyle="--",
        linewidth=2,
        label=f"Mean (No Field): {mean_z_nofield:.2f} mm",
    )
    ax.axvline(
        mean_z_withfield,
        color="#e74c3c",
        linestyle="--",
        linewidth=2,
        label=f"Mean (With Field): {mean_z_withfield:.2f} mm",
    )

    # Add statistics annotation
    altitude_diff = abs(mean_z_withfield - mean_z_nofield)
    altitude_diff_percent = (
        (altitude_diff / abs(mean_z_nofield)) * 100 if mean_z_nofield != 0 else 0
    )

    ax.annotate(
        f"Altitude Difference: {altitude_diff:.2f} mm ({altitude_diff_percent:.1f}%)",
        xy=(0.98, 0.95),
        xycoords="axes fraction",
        ha="right",
        va="top",
        fontsize=14,
        bbox=dict(boxstyle="round,pad=0.4", fc="#f8f9fa", ec="#d3d3d3", alpha=0.9),
    )

    ax.set_xlabel("Altitude (mm)", fontsize=16)
    ax.set_ylabel("Normalized Frequency", fontsize=16)
    ax.set_title("Altitude Distribution Comparison", fontsize=20, fontweight="bold")

    # Create a custom legend with enhanced styling
    legend = ax.legend(
        fontsize=14, frameon=True, fancybox=True, framealpha=0.9, loc="upper right"
    )
    legend.get_frame().set_facecolor("#f8f9fa")
    legend.get_frame().set_edgecolor("#d3d3d3")

    # Add grid for better readability
    ax.grid(True, alpha=0.3, linestyle="--")

    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"altitude_distribution_histogram.{plot_format}"),
        dpi=300,
    )
    plt.close(fig)

    # 3. Create a 2D density heatmap of X,Y positions
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 8))

    # No Field
    h1 = ax1.hist2d(
        end_x_nofield,
        end_y_nofield,
        bins=100,
        cmap=ELECTRON_CMAP,
        norm=colors.LogNorm(),
    )
    ax1.set_aspect("equal")
    ax1.set_xlabel("X (mm)", fontsize=14)
    ax1.set_ylabel("Y (mm)", fontsize=14)
    ax1.set_title(
        "Electron End Positions (X-Y) - No Field", fontsize=16, fontweight="bold"
    )
    cbar1 = plt.colorbar(h1[3], ax=ax1)
    cbar1.set_label("Counts (log scale)", fontsize=12)

    # With Field
    h2 = ax2.hist2d(
        end_x_withfield,
        end_y_withfield,
        bins=100,
        cmap=ELECTRON_CMAP,
        norm=colors.LogNorm(),
    )
    ax2.set_aspect("equal")
    ax2.set_xlabel("X (mm)", fontsize=14)
    ax2.set_ylabel("Y (mm)", fontsize=14)
    ax2.set_title(
        "Electron End Positions (X-Y) - With Field", fontsize=16, fontweight="bold"
    )
    cbar2 = plt.colorbar(h2[3], ax=ax2)
    cbar2.set_label("Counts (log scale)", fontsize=12)

    # Set the same limits for both plots for direct comparison
    x_min = min(np.min(end_x_nofield), np.min(end_x_withfield))
    x_max = max(np.max(end_x_nofield), np.max(end_x_withfield))
    y_min = min(np.min(end_y_nofield), np.min(end_y_withfield))
    y_max = max(np.max(end_y_nofield), np.max(end_y_withfield))

    ax1.set_xlim(x_min, x_max)
    ax1.set_ylim(y_min, y_max)
    ax2.set_xlim(x_min, x_max)
    ax2.set_ylim(y_min, y_max)

    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"xy_density_comparison.{plot_format}"),
        dpi=300,
    )
    plt.close(fig)


def correlate_with_ionization(
    electron_data, ion_data, is_magnetic_field, output_dir, plot_format="png"
):
    """
    Correlate electron distribution with ionization pattern.
    Parameters:
    -----------
    electron_data : dict
        Electron position data
    ion_data : DataFrame
        Ionization data
    is_magnetic_field : bool
        Whether this is data with magnetic field
    output_dir : str
        Directory to save output plots
    plot_format : str
        Format for output plots (png, pdf, etc.)
    """
    if electron_data is None or ion_data is None:
        print("Error: Missing data for correlation analysis")
        return

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Calculate electron density by altitude
    if USE_GPU:
        # Move data to GPU
        end_z_gpu = cp.array(electron_data["end_z"])
        hist_e, bin_edges = cp.histogram(end_z_gpu, bins=50)
        hist_e = cp.asnumpy(hist_e)
        bin_edges = cp.asnumpy(bin_edges)
    else:
        hist_e, bin_edges = np.histogram(electron_data["end_z"], bins=50)

    bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2

    # Create a dataframe with electron density and altitude
    electron_df = pd.DataFrame({"altitude": bin_centers, "electron_density": hist_e})

    # Resample ionization data to match electron altitude bins if needed
    # This depends on how ion_data is structured
    if "depth" in ion_data.columns and "ionization" in ion_data.columns:
        # Create interpolation function
        from scipy.interpolate import interp1d

        f = interp1d(
            ion_data["depth"],
            ion_data["ionization"],
            bounds_error=False,
            fill_value="extrapolate",
        )
        # Interpolate ionization at electron altitude bins
        electron_df["ionization"] = f(electron_df["altitude"])

        # Calculate correlation
        correlation = np.corrcoef(
            electron_df["electron_density"], electron_df["ionization"]
        )[0, 1]

        # Plot correlation
        fig, ax1 = plt.subplots(figsize=(10, 6))
        color = "tab:blue"
        ax1.set_xlabel("Altitude (mm)")
        ax1.set_ylabel("Electron Density", color=color)
        ax1.plot(electron_df["altitude"], electron_df["electron_density"], color=color)
        ax1.tick_params(axis="y", labelcolor=color)

        ax2 = ax1.twinx()
        color = "tab:red"
        ax2.set_ylabel("Ionization", color=color)
        ax2.plot(electron_df["altitude"], electron_df["ionization"], color=color)
        ax2.tick_params(axis="y", labelcolor=color)

        field_label = (
            "With Magnetic Field" if is_magnetic_field else "No Magnetic Field"
        )
        plt.title(
            f"Electron Density vs. Ionization - {field_label}\nCorrelation: {correlation:.3f}"
        )
        fig.tight_layout()
        filename = (
            f"electron_ionization_correlation_withfield.{plot_format}"
            if is_magnetic_field
            else f"electron_ionization_correlation_nofield.{plot_format}"
        )
        plt.savefig(os.path.join(output_dir, filename), dpi=300)
        plt.close(fig)

    # Calculate radial displacement if not already done
    if "radial_displacement" not in electron_data:
        if USE_GPU:
            # Calculate on GPU
            end_x_gpu = cp.array(electron_data["end_x"])
            end_y_gpu = cp.array(electron_data["end_y"])
            r_displacement = cp.sqrt(end_x_gpu**2 + end_y_gpu**2)
            electron_data["radial_displacement"] = cp.asnumpy(r_displacement)
        else:
            # Calculate on CPU
            electron_data["radial_displacement"] = np.sqrt(
                electron_data["end_x"] ** 2 + electron_data["end_y"] ** 2
            )

    # Create density scatter plot
    fig, ax = plt.subplots(figsize=(10, 6))
    h = ax.hist2d(
        electron_data["radial_displacement"],
        electron_data["end_z"],
        bins=[50, 50],
        cmap="viridis",
        norm=colors.LogNorm(),
    )
    plt.colorbar(h[3], ax=ax, label="Count")
    ax.set_xlabel("Radial Distance from Beam Axis (mm)")
    ax.set_ylabel("Altitude (mm)")
    field_label = "With Magnetic Field" if is_magnetic_field else "No Magnetic Field"
    ax.set_title(f"Electron Distribution - {field_label}")
    plt.tight_layout()
    filename = (
        f"electron_distribution_withfield.{plot_format}"
        if is_magnetic_field
        else f"electron_distribution_nofield.{plot_format}"
    )
    plt.savefig(os.path.join(output_dir, filename), dpi=300)
    plt.close(fig)


def calculate_trajectory_statistics(nofield_data, withfield_data):
    """
    Calculate comparative statistics between the two datasets.
    Parameters:
    -----------
    nofield_data : dict
        Electron data without magnetic field
    withfield_data : dict
        Electron data with magnetic field
    Returns:
    --------
    dict: Dictionary with comparative statistics
    """
    if nofield_data is None or withfield_data is None:
        return None

    stats_dict = {}

    # Calculate radial distances
    if USE_GPU:
        # Calculate on GPU
        nf_end_x = cp.array(nofield_data["end_x"])
        nf_end_y = cp.array(nofield_data["end_y"])
        wf_end_x = cp.array(withfield_data["end_x"])
        wf_end_y = cp.array(withfield_data["end_y"])

        r_nofield_gpu = cp.sqrt(nf_end_x**2 + nf_end_y**2)
        r_withfield_gpu = cp.sqrt(wf_end_x**2 + wf_end_y**2)

        # Move back to CPU for statistical tests and further processing
        r_nofield = cp.asnumpy(r_nofield_gpu)
        r_withfield = cp.asnumpy(r_withfield_gpu)

        # Calculate GPU-accelerated statistics
        nf_end_z = cp.array(nofield_data["end_z"])
        wf_end_z = cp.array(withfield_data["end_z"])

        stats_dict["radial_distribution"] = {
            "nofield_mean": float(cp.mean(r_nofield_gpu)),
            "nofield_std": float(cp.std(r_nofield_gpu)),
            "withfield_mean": float(cp.mean(r_withfield_gpu)),
            "withfield_std": float(cp.std(r_withfield_gpu)),
            "percent_change": (
                float(cp.mean(r_withfield_gpu)) - float(cp.mean(r_nofield_gpu))
            )
            / float(cp.mean(r_nofield_gpu))
            * 100,
        }

        stats_dict["altitude_distribution"] = {
            "nofield_mean": float(cp.mean(nf_end_z)),
            "nofield_std": float(cp.std(nf_end_z)),
            "withfield_mean": float(cp.mean(wf_end_z)),
            "withfield_std": float(cp.std(wf_end_z)),
            "percent_change": (float(cp.mean(wf_end_z)) - float(cp.mean(nf_end_z)))
            / float(cp.mean(nf_end_z))
            * 100,
        }
    else:
        # Calculate on CPU
        r_nofield = np.sqrt(nofield_data["end_x"] ** 2 + nofield_data["end_y"] ** 2)
        r_withfield = np.sqrt(
            withfield_data["end_x"] ** 2 + withfield_data["end_y"] ** 2
        )

        stats_dict["radial_distribution"] = {
            "nofield_mean": np.mean(r_nofield),
            "nofield_std": np.std(r_nofield),
            "withfield_mean": np.mean(r_withfield),
            "withfield_std": np.std(r_withfield),
            "percent_change": (np.mean(r_withfield) - np.mean(r_nofield))
            / np.mean(r_nofield)
            * 100,
        }

        stats_dict["altitude_distribution"] = {
            "nofield_mean": np.mean(nofield_data["end_z"]),
            "nofield_std": np.std(nofield_data["end_z"]),
            "withfield_mean": np.mean(withfield_data["end_z"]),
            "withfield_std": np.std(withfield_data["end_z"]),
            "percent_change": (
                np.mean(withfield_data["end_z"]) - np.mean(nofield_data["end_z"])
            )
            / np.mean(nofield_data["end_z"])
            * 100,
        }

    # Perform statistical tests on CPU (scipy doesn't support GPU)
    # Two-sample Kolmogorov-Smirnov test for distribution difference
    ks_stat_r, ks_pval_r = stats.ks_2samp(r_nofield, r_withfield)
    ks_stat_z, ks_pval_z = stats.ks_2samp(
        nofield_data["end_z"], withfield_data["end_z"]
    )

    stats_dict["radial_distribution"]["ks_statistic"] = ks_stat_r
    stats_dict["radial_distribution"]["ks_pvalue"] = ks_pval_r

    stats_dict["altitude_distribution"]["ks_statistic"] = ks_stat_z
    stats_dict["altitude_distribution"]["ks_pvalue"] = ks_pval_z

    # Calculate confinement metrics
    stats_dict["confinement"] = {
        "nofield_radial_95percentile": np.percentile(r_nofield, 95),
        "withfield_radial_95percentile": np.percentile(r_withfield, 95),
        "confinement_factor": np.percentile(r_nofield, 95)
        / np.percentile(r_withfield, 95),
    }

    return stats_dict


def generate_summary_report(stats, output_dir):
    """
    Generate a summary report of the electron trajectory analysis.
    Parameters:
    -----------
    stats : dict
        Dictionary with statistics
    output_dir : str
        Directory to save output report
    """
    if stats is None:
        return

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Format the report
    report_lines = [
        "Electron Trajectory Analysis Summary",
        "====================================",
        "",
        "1. Radial Distribution Statistics:",
        f"   - No Field Mean: {stats['radial_distribution']['nofield_mean']:.2f} mm",
        f"   - With Field Mean: {stats['radial_distribution']['withfield_mean']:.2f} mm",
        f"   - Percent Change: {stats['radial_distribution']['percent_change']:.2f}%",
        f"   - KS Test p-value: {stats['radial_distribution']['ks_pvalue']:.4f}",
        "",
        "2. Altitude Distribution Statistics:",
        f"   - No Field Mean: {stats['altitude_distribution']['nofield_mean']:.2f} mm",
        f"   - With Field Mean: {stats['altitude_distribution']['withfield_mean']:.2f} mm",
        f"   - Percent Change: {stats['altitude_distribution']['percent_change']:.2f}%",
        f"   - KS Test p-value: {stats['altitude_distribution']['ks_pvalue']:.4f}",
        "",
        "3. Confinement Analysis:",
        f"   - No Field 95% Radius: {stats['confinement']['nofield_radial_95percentile']:.2f} mm",
        f"   - With Field 95% Radius: {stats['confinement']['withfield_radial_95percentile']:.2f} mm",
        f"   - Confinement Factor: {stats['confinement']['confinement_factor']:.2f}",
        "     (ratio > 1 indicates magnetic confinement effect)",
        "",
        "4. Interpretation:",
        "   - "
        + (
            "Strong evidence of magnetic confinement"
            if stats["confinement"]["confinement_factor"] > 1.5
            else "Moderate evidence of magnetic confinement"
            if stats["confinement"]["confinement_factor"] > 1.1
            else "Minimal magnetic confinement effect"
        ),
        "   - "
        + (
            "Significant change in altitude distribution"
            if stats["altitude_distribution"]["ks_pvalue"] < 0.05
            else "No significant change in altitude distribution"
        ),
        "",
        "5. Implications for Ionization:",
        "   - "
        + (
            "The magnetic field significantly alters electron trajectories, which should affect the spatial distribution of ionization events."
            if stats["radial_distribution"]["ks_pvalue"] < 0.05
            else "Magnetic field effects on electron trajectories are minimal, suggesting limited impact on ionization distribution."
        ),
        "   - "
        + (
            "Enhanced confinement suggests more localized energy deposition in the magnetic field case."
            if stats["confinement"]["confinement_factor"] > 1.1
            else "Limited confinement effect suggests similar energy deposition patterns with or without magnetic field."
        ),
    ]

    # Write report to file
    with open(os.path.join(output_dir, "electron_trajectory_summary.txt"), "w") as f:
        f.write("\n".join(report_lines))


def main():
    parser = argparse.ArgumentParser(
        description="Analyze electron trajectories and correlate with ionization patterns."
    )
    parser.add_argument(
        "--nofield",
        required=True,
        help="Electron data file without magnetic field (.root or .csv)",
        dest="nofield_electron",
    )
    parser.add_argument(
        "--withfield",
        required=True,
        help="Electron data file with magnetic field (.root or .csv)",
        dest="withfield_electron",
    )
    parser.add_argument(
        "--nofield-ion",
        help="Ionization data file without magnetic field (.root or .csv)",
    )
    parser.add_argument(
        "--withfield-ion",
        help="Ionization data file with magnetic field (.root or .csv)",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="electron_analysis",
        help="Output directory for plots and reports",
    )
    parser.add_argument(
        "--plot-format",
        default="png",
        choices=["png", "pdf", "jpg", "svg"],
        help="Format for output plots",
    )
    parser.add_argument(
        "--num-threads",
        type=int,
        default=multiprocessing.cpu_count(),
        help="Number of threads to use for parallel processing",
    )
    parser.add_argument(
        "--use-gpu",
        action="store_true",
        help="Use GPU acceleration if available",
    )

    args = parser.parse_args()

    # Set thread count for parallel processing
    os.environ["NUMEXPR_NUM_THREADS"] = str(args.num_threads)
    os.environ["MKL_NUM_THREADS"] = str(args.num_threads)
    os.environ["OMP_NUM_THREADS"] = str(args.num_threads)

    global USE_GPU
    if args.use_gpu and not USE_GPU:
        print("GPU acceleration requested but CuPy not available. Using CPU instead.")
    elif args.use_gpu and USE_GPU:
        print(
            f"Using GPU acceleration with {args.num_threads} CPU threads for auxiliary processing"
        )
    else:
        USE_GPU = False
        print(f"Using CPU-only mode with {args.num_threads} threads")

    # Read electron data
    print("Reading electron data without magnetic field...")
    _, ext = os.path.splitext(args.nofield_electron)
    nofield_data = (
        read_electron_data(args.nofield_electron)
        if ext.lower() == ".root"
        else read_electron_data_csv(args.nofield_electron)
    )

    print("Reading electron data with magnetic field...")
    _, ext = os.path.splitext(args.withfield_electron)
    withfield_data = (
        read_electron_data(args.withfield_electron)
        if ext.lower() == ".root"
        else read_electron_data_csv(args.withfield_electron)
    )

    if nofield_data is None or withfield_data is None:
        print("Error: Failed to read one or both electron data files")
        return 1

    # Calculate radial displacement
    if USE_GPU:
        # Calculate on GPU
        nf_end_x = cp.array(nofield_data["end_x"])
        nf_end_y = cp.array(nofield_data["end_y"])
        wf_end_x = cp.array(withfield_data["end_x"])
        wf_end_y = cp.array(withfield_data["end_y"])

        nofield_data["radial_displacement"] = cp.asnumpy(
            cp.sqrt(nf_end_x**2 + nf_end_y**2)
        )
        withfield_data["radial_displacement"] = cp.asnumpy(
            cp.sqrt(wf_end_x**2 + wf_end_y**2)
        )
    else:
        # Calculate on CPU
        nofield_data["radial_displacement"] = np.sqrt(
            nofield_data["end_x"] ** 2 + nofield_data["end_y"] ** 2
        )
        withfield_data["radial_displacement"] = np.sqrt(
            withfield_data["end_x"] ** 2 + withfield_data["end_y"] ** 2
        )

    # Calculate statistics
    print("Calculating trajectory statistics...")
    stats = calculate_trajectory_statistics(nofield_data, withfield_data)

    # Use ThreadPoolExecutor for parallel execution of plotting functions
    with ThreadPoolExecutor(max_workers=args.num_threads) as executor:
        # Generate plots
        print("Generating comparative plots...")
        plot_future = executor.submit(
            plot_electron_end_positions,
            nofield_data,
            withfield_data,
            args.output_dir,
            args.plot_format,
        )

        # Read and process ionization data in parallel if provided
        ion_futures = []

        if args.nofield_ion:
            print("Reading ionization data without magnetic field...")
            nofield_ion_future = executor.submit(read_ionization_data, args.nofield_ion)
            ion_futures.append((nofield_ion_future, False))

        if args.withfield_ion:
            print("Reading ionization data with magnetic field...")
            withfield_ion_future = executor.submit(
                read_ionization_data, args.withfield_ion
            )
            ion_futures.append((withfield_ion_future, True))

        # Wait for plot to complete
        plot_future.result()

        # Process ionization data when ready
        for future, is_field in ion_futures:
            ion_data = future.result()
            if ion_data is not None:
                print(
                    f"Correlating electron distribution with ionization ({'with' if is_field else 'no'} field)..."
                )
                electron_data = withfield_data if is_field else nofield_data
                correlate_with_ionization(
                    electron_data, ion_data, is_field, args.output_dir, args.plot_format
                )

    # Generate summary report
    print("Generating summary report...")
    generate_summary_report(stats, args.output_dir)

    print(f"Analysis complete. Results saved to {args.output_dir}/")
    return 0


if __name__ == "__main__":
    exit(main())
