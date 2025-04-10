#!/usr/bin/env python3
"""
Analyze electron time evolution and energy deposition patterns from GEANT4 simulations.
This script processes the time-dependent data to determine when electron effects end
after a burst-mode proton beam and analyzes the spatial energy deposition patterns.
"""

import argparse
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import uproot
from scipy import signal
import multiprocessing
from concurrent.futures import ThreadPoolExecutor

# Check if GPU acceleration is available
USE_GPU = False
try:
    import cupy as cp

    USE_GPU = True
    print("GPU acceleration enabled using CuPy")
except ImportError:
    print("CuPy not available. Using NumPy on CPU")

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
        "legend.fontsize": 12,
        "xtick.labelsize": 12,
        "ytick.labelsize": 12,
        "lines.linewidth": 3,
        "grid.alpha": 0.5,
        "grid.linestyle": "--",
    }
)


def read_electron_time_data(filename):
    """Read electron time analysis data from ROOT file."""
    try:
        # Try to read with uproot first
        with uproot.open(filename) as file:
            if "ElectronTimeAnalysis" in file:
                tree = file["ElectronTimeAnalysis"]
                data = tree.arrays(library="pd")
                print(f"Successfully read electron time data from {filename}")
                return data
    except Exception as e:
        print(f"Error reading electron time data with uproot: {e}")
    print("Falling back to CSV format")
    # Try to read from CSV if ROOT file reading fails
    csv_filename = filename.replace(".root", "_electron_time.csv")
    if os.path.exists(csv_filename):
        return pd.read_csv(csv_filename)
    print(f"Failed to read electron time data from {filename} or {csv_filename}")
    return None


def read_electron_data(filename):
    """Read electron trajectory data from ROOT file."""
    try:
        # Try to read with uproot first
        with uproot.open(filename) as file:
            if "Electrons" in file:
                tree = file["Electrons"]
                data = tree.arrays(library="pd")
                print(f"Successfully read electron trajectory data from {filename}")
                return data
    except Exception as e:
        print(f"Error reading electron data with uproot: {e}")
    print("Falling back to CSV format")
    # Try to read from CSV if ROOT file reading fails
    csv_filename = filename.replace(".root", "_electrons.csv")
    if os.path.exists(csv_filename):
        return pd.read_csv(csv_filename)
    print(f"Failed to read electron data from {filename} or {csv_filename}")
    return None


def determine_electron_end_time(time_data, threshold=0.01):
    """
    Determine when electron effects effectively end.
    Args:
        time_data: DataFrame with time-based electron data
        threshold: Fraction of peak activity below which we consider effects to be ended
    Returns:
        end_time: Time when electron effects end (in ns)
    """
    # If we have InstantEdep_keV column, use it, otherwise use ElectronsActive
    if "InstantEdep_keV" in time_data.columns:
        activity_col = "InstantEdep_keV"
    else:
        activity_col = "ElectronsActive"

    # Sort by time
    time_data = time_data.sort_values("Time_ns")

    # Smooth the data to reduce noise
    window_size = min(
        15, len(time_data) // 5
    )  # Use at most 1/5 of data points for window
    if window_size < 3:
        window_size = 3  # Minimum window size
    if window_size % 2 == 0:
        window_size += 1  # Ensure odd window size

    # Apply smoothing
    activity = time_data[activity_col].values

    # Use GPU for signal processing if available
    if USE_GPU:
        # Move data to GPU
        activity_gpu = cp.array(activity)
        # We don't have direct GPU equivalent for savgol_filter,
        # so we use a moving average as an alternative
        kernel_size = window_size
        kernel = cp.ones(kernel_size) / kernel_size
        # Pad the signal to maintain size
        padded = cp.pad(activity_gpu, (kernel_size // 2, kernel_size // 2), mode="edge")
        # Apply convolution
        smoothed_activity_gpu = cp.convolve(padded, kernel, mode="valid")
        # Move back to CPU
        smoothed_activity = cp.asnumpy(smoothed_activity_gpu)
    else:
        # Use CPU version
        smoothed_activity = signal.savgol_filter(activity, window_size, 2)

    # Find the maximum activity
    max_activity = max(smoothed_activity)

    # Find when activity drops below threshold of maximum
    threshold_value = max_activity * threshold
    for i, act in enumerate(smoothed_activity):
        if (
            i > len(smoothed_activity) // 3 and act < threshold_value
        ):  # Skip first third to avoid early false positives
            end_time = time_data["Time_ns"].iloc[i]
            return end_time

    # If we never drop below threshold, return the last time point
    return time_data["Time_ns"].max()


def calculate_spatial_metrics(electron_data):
    """
    Calculate spatial metrics for electron data.
    Args:
        electron_data: DataFrame with electron trajectory data
    Returns:
        electron_data: Updated DataFrame with calculated metrics
    """
    # Calculate midpoint positions for each electron track
    if all(
        col in electron_data.columns
        for col in ["initX", "initY", "initZ", "endX", "endY", "endZ"]
    ):
        if USE_GPU:
            # Move data to GPU for faster computation
            initX_gpu = cp.array(electron_data["initX"].values)
            initY_gpu = cp.array(electron_data["initY"].values)
            initZ_gpu = cp.array(electron_data["initZ"].values)
            endX_gpu = cp.array(electron_data["endX"].values)
            endY_gpu = cp.array(electron_data["endY"].values)
            endZ_gpu = cp.array(electron_data["endZ"].values)

            # Calculate midpoints
            midX_gpu = (initX_gpu + endX_gpu) / 2
            midY_gpu = (initY_gpu + endY_gpu) / 2
            midZ_gpu = (initZ_gpu + endZ_gpu) / 2

            # Calculate displacement vectors
            dispX_gpu = endX_gpu - initX_gpu
            dispY_gpu = endY_gpu - initY_gpu
            dispZ_gpu = endZ_gpu - initZ_gpu

            # Calculate displacement magnitude
            displacement_gpu = cp.sqrt(dispX_gpu**2 + dispY_gpu**2 + dispZ_gpu**2)

            # Calculate radial position
            radial_pos_gpu = cp.sqrt(midX_gpu**2 + midY_gpu**2)

            # Move back to CPU
            electron_data["midX"] = cp.asnumpy(midX_gpu)
            electron_data["midY"] = cp.asnumpy(midY_gpu)
            electron_data["midZ"] = cp.asnumpy(midZ_gpu)
            electron_data["dispX"] = cp.asnumpy(dispX_gpu)
            electron_data["dispY"] = cp.asnumpy(dispY_gpu)
            electron_data["dispZ"] = cp.asnumpy(dispZ_gpu)
            electron_data["displacement"] = cp.asnumpy(displacement_gpu)
            electron_data["radial_pos"] = cp.asnumpy(radial_pos_gpu)
        else:
            # CPU implementation
            electron_data["midX"] = (electron_data["initX"] + electron_data["endX"]) / 2
            electron_data["midY"] = (electron_data["initY"] + electron_data["endY"]) / 2
            electron_data["midZ"] = (electron_data["initZ"] + electron_data["endZ"]) / 2

            # Calculate displacement vectors
            electron_data["dispX"] = electron_data["endX"] - electron_data["initX"]
            electron_data["dispY"] = electron_data["endY"] - electron_data["initY"]
            electron_data["dispZ"] = electron_data["endZ"] - electron_data["initZ"]

            # Calculate displacement magnitude
            electron_data["displacement"] = np.sqrt(
                electron_data["dispX"] ** 2
                + electron_data["dispY"] ** 2
                + electron_data["dispZ"] ** 2
            )

            # Calculate radial position
            electron_data["radial_pos"] = np.sqrt(
                electron_data["midX"] ** 2 + electron_data["midY"] ** 2
            )

    # Calculate electron lifetime if time data is present
    if "startTime" in electron_data.columns and "endTime" in electron_data.columns:
        electron_data["lifetime"] = (
            electron_data["endTime"] - electron_data["startTime"]
        )

    return electron_data


def analyze_spatial_energy_deposition(electron_data, output_dir, plot_format="png"):
    """
    Analyze the spatial distribution of energy deposition by electrons.
    Args:
        electron_data: DataFrame with electron trajectory data
        output_dir: Directory to save output figures
        plot_format: Format for output plots (png, pdf, etc.)
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Ensure we have the necessary calculated fields
    electron_data = calculate_spatial_metrics(electron_data)

    # Plot 2D energy deposition maps
    # XY Plane (Horizontal slice)
    if "energy" in electron_data.columns and "midX" in electron_data.columns:
        plt.figure(figsize=(10, 8))
        plt.hexbin(
            electron_data["midX"],
            electron_data["midY"],
            C=electron_data["energy"],
            gridsize=50,
            cmap="viridis",
            norm=LogNorm(),
            reduce_C_function=np.sum,
        )
        plt.colorbar(label="Energy Deposition (keV)")
        plt.xlabel("X Position (mm)")
        plt.ylabel("Y Position (mm)")
        plt.title("Energy Deposition - XY Plane")
        plt.tight_layout()
        plt.savefig(
            os.path.join(output_dir, f"energy_deposition_xy.{plot_format}"), dpi=300
        )
        plt.close()

        # XZ Plane (Vertical slice)
        plt.figure(figsize=(10, 8))
        plt.hexbin(
            electron_data["midX"],
            electron_data["midZ"],
            C=electron_data["energy"],
            gridsize=50,
            cmap="viridis",
            norm=LogNorm(),
            reduce_C_function=np.sum,
        )
        plt.colorbar(label="Energy Deposition (keV)")
        plt.xlabel("X Position (mm)")
        plt.ylabel("Z Position (Altitude) (mm)")
        plt.title("Energy Deposition - XZ Plane")
        plt.tight_layout()
        plt.savefig(
            os.path.join(output_dir, f"energy_deposition_xz.{plot_format}"), dpi=300
        )
        plt.close()

        # Radial distribution vs altitude
        if "radial_pos" in electron_data.columns:
            plt.figure(figsize=(10, 8))
            plt.hexbin(
                electron_data["radial_pos"],
                electron_data["midZ"],
                C=electron_data["energy"],
                gridsize=50,
                cmap="viridis",
                norm=LogNorm(),
                reduce_C_function=np.sum,
            )
            plt.colorbar(label="Energy Deposition (keV)")
            plt.xlabel("Radial Position (mm)")
            plt.ylabel("Altitude (mm)")
            plt.title("Energy Deposition - Radial vs Altitude")
            plt.tight_layout()
            plt.savefig(
                os.path.join(output_dir, f"energy_deposition_radial.{plot_format}"),
                dpi=300,
            )
            plt.close()


def plot_electron_lifetime(electron_data, output_dir, plot_format="png"):
    """
    Plot electron lifetime distribution.
    """
    plt.figure(figsize=(10, 6))
    plt.hist(electron_data["lifetime"], bins=50, alpha=0.7)
    plt.xlabel("Electron Lifetime (ns)")
    plt.ylabel("Count")
    plt.title("Electron Lifetime Distribution")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"electron_lifetime_dist.{plot_format}"), dpi=300
    )
    plt.close()


def plot_electron_end_time(electron_data, output_dir, plot_format="png"):
    """
    Plot electron end time distribution.
    """
    plt.figure(figsize=(10, 6))
    plt.hist(electron_data["endTime"], bins=50, alpha=0.7)
    plt.xlabel("Electron End Time (ns)")
    plt.ylabel("Count")
    plt.title("Electron End Time Distribution")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"electron_end_time_dist.{plot_format}"), dpi=300
    )
    plt.close()


def plot_energy_vs_time(electron_data, output_dir, plot_format="png"):
    """
    Plot electron energy vs time.
    """
    plt.figure(figsize=(10, 6))
    plt.scatter(electron_data["endTime"], electron_data["energy"], alpha=0.5, s=2)
    plt.xlabel("Time (ns)")
    plt.ylabel("Electron Energy (keV)")
    plt.title("Electron Energy vs. Time")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"electron_energy_vs_time.{plot_format}"), dpi=300
    )
    plt.close()


def plot_active_electrons(time_data, output_dir, plot_format="png"):
    """Plot active electrons vs time with enhanced styling."""
    plt.figure(figsize=(12, 6))
    plt.plot(
        time_data["Time_ns"],
        time_data["ElectronsActive"],
        "-o",
        markersize=4,
        color="#1f77b4",
        label="Active Electrons",
    )
    plt.xlabel("Time (ns)", fontsize=16)
    plt.ylabel("Active Electrons", fontsize=16)
    plt.title("Number of Active Electrons vs. Time", fontsize=18, fontweight="bold")
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"active_electrons_vs_time.{plot_format}"), dpi=300
    )
    plt.close()


def plot_energy_deposition_rate(time_data, output_dir, plot_format="png"):
    """Plot energy deposition rate vs time with enhanced styling."""
    plt.figure(figsize=(12, 6))
    plt.plot(
        time_data["Time_ns"],
        time_data["InstantEdep_keV"],
        "-o",
        markersize=4,
        color="#ff7f0e",
        label="Energy Deposition Rate",
    )
    plt.xlabel("Time (ns)", fontsize=16)
    plt.ylabel("Energy Deposition Rate (keV/ns)", fontsize=16)
    plt.title(
        "Electron Energy Deposition Rate vs. Time", fontsize=18, fontweight="bold"
    )
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"energy_deposition_rate.{plot_format}"), dpi=300
    )
    plt.close()


def plot_cumulative_energy(time_data, output_dir, plot_format="png"):
    """
    Plot cumulative energy deposition.
    """
    plt.figure(figsize=(12, 6))
    plt.plot(time_data["Time_ns"], time_data["CumulativeEdep_keV"], "-")
    plt.xlabel("Time (ns)")
    plt.ylabel("Cumulative Energy Deposition (keV)")
    plt.title("Cumulative Electron Energy Deposition vs. Time")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, f"cumulative_energy_deposition.{plot_format}"), dpi=300
    )
    plt.close()


def analyze_time_evolution(
    electron_data, time_data, output_dir, plot_format="png", num_threads=1
):
    """
    Analyze the time evolution of electron effects.
    Args:
        electron_data: DataFrame with electron trajectory data
        time_data: DataFrame with time-based electron data
        output_dir: Directory to save output figures
        plot_format: Format for output plots (png, pdf, etc.)
        num_threads: Number of threads to use for parallel plotting
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Create placeholder file if no data
    if electron_data is None and time_data is None:
        with open(os.path.join(output_dir, "no_time_data.txt"), "w") as f:
            f.write("No time-based electron data was available for analysis.\n")
            f.write(
                "This could be because the ROOT file didn't contain the necessary data,\n"
            )
            f.write(
                "or because the GEANT4 simulation didn't produce time-resolved data.\n"
            )
        return

    # Use ThreadPoolExecutor for parallel plotting
    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        futures = []

        # Analyze time distribution of electrons
        if (
            electron_data is not None
            and "startTime" in electron_data.columns
            and "endTime" in electron_data.columns
        ):
            # Calculate lifetime if not already done
            if "lifetime" not in electron_data.columns:
                electron_data["lifetime"] = (
                    electron_data["endTime"] - electron_data["startTime"]
                )

            # Plot electron lifetime distribution
            futures.append(
                executor.submit(
                    plot_electron_lifetime, electron_data, output_dir, plot_format
                )
            )

            # Plot electron end time distribution
            futures.append(
                executor.submit(
                    plot_electron_end_time, electron_data, output_dir, plot_format
                )
            )

        # Analyze energy vs. time
        if (
            electron_data is not None
            and "energy" in electron_data.columns
            and "endTime" in electron_data.columns
        ):
            futures.append(
                executor.submit(
                    plot_energy_vs_time, electron_data, output_dir, plot_format
                )
            )

        # Plot time-based electron activity data
        if time_data is not None:
            # Sort by time
            time_data = time_data.sort_values("Time_ns")

            # Plot active electrons vs time
            if "ElectronsActive" in time_data.columns:
                futures.append(
                    executor.submit(
                        plot_active_electrons, time_data, output_dir, plot_format
                    )
                )

            # Plot energy deposition rate vs time
            if "InstantEdep_keV" in time_data.columns:
                futures.append(
                    executor.submit(
                        plot_energy_deposition_rate, time_data, output_dir, plot_format
                    )
                )

            # Plot cumulative energy deposition
            if "CumulativeEdep_keV" in time_data.columns:
                futures.append(
                    executor.submit(
                        plot_cumulative_energy, time_data, output_dir, plot_format
                    )
                )

        # Wait for all plotting to complete
        for future in futures:
            future.result()


def create_summary_report(electron_data, time_data, end_time, output_dir):
    """
    Create a summary report with key statistics.
    Args:
        electron_data: DataFrame with electron trajectory data
        time_data: DataFrame with time-based electron data
        end_time: Calculated time when electron effects end (in ns)
        output_dir: Directory to save the report
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    with open(os.path.join(output_dir, "electron_effects_summary.txt"), "w") as f:
        f.write("===== Electron Effects Analysis Summary =====\n\n")

        if end_time is not None:
            f.write(f"Electron effects end time: {end_time:.2f} ns\n\n")
        else:
            f.write("Electron effects end time: Not determined (insufficient data)\n\n")

        if electron_data is not None:
            f.write(f"Total electrons tracked: {len(electron_data)}\n")

            if "energy" in electron_data.columns:
                f.write(
                    f"Average electron energy: {electron_data['energy'].mean():.2f} keV\n"
                )
                f.write(
                    f"Maximum electron energy: {electron_data['energy'].max():.2f} keV\n"
                )

            if "lifetime" in electron_data.columns:
                f.write(
                    f"Average electron lifetime: {electron_data['lifetime'].mean():.2f} ns\n"
                )
                f.write(
                    f"Maximum electron lifetime: {electron_data['lifetime'].max():.2f} ns\n"
                )

            if "displacement" in electron_data.columns:
                f.write(
                    f"Average electron displacement: {electron_data['displacement'].mean():.2f} mm\n"
                )
                f.write(
                    f"Maximum electron displacement: {electron_data['displacement'].max():.2f} mm\n"
                )

        if time_data is not None:
            if "ElectronsActive" in time_data.columns:
                f.write(
                    f"Maximum active electrons: {time_data['ElectronsActive'].max()}\n"
                )

            if "CumulativeEdep_keV" in time_data.columns:
                f.write(
                    f"Total energy deposition: {time_data['CumulativeEdep_keV'].max():.2f} keV\n"
                )

            if "InstantEdep_keV" in time_data.columns:
                f.write(
                    f"Maximum energy deposition rate: {time_data['InstantEdep_keV'].max():.2f} keV/ns\n"
                )


def main():
    parser = argparse.ArgumentParser(
        description="Analyze electron time effects from GEANT4 simulation."
    )
    parser.add_argument(
        "--input", type=str, required=True, help="ROOT file from GEANT4 simulation"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="analysis/electron_time_effects",
        help="Output directory for plots and data (default: analysis/electron_time_effects)",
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

    # Set environment variables for parallel numerical libraries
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

    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)

    # Read electron time data
    time_data = read_electron_time_data(args.input)

    # Read electron trajectory data
    electron_data = read_electron_data(args.input)

    # Use ThreadPoolExecutor for parallel execution
    with ThreadPoolExecutor(max_workers=args.num_threads) as executor:
        # Start tasks in parallel

        # Task 1: Determine when electron effects end
        if time_data is not None:
            end_time_future = executor.submit(determine_electron_end_time, time_data)
        else:
            end_time_future = None
            print(
                "Could not determine electron effects end time: No time data available"
            )

        # Task 2: Analyze spatial energy deposition (heavier computation)
        if electron_data is not None:
            # Calculate spatial metrics first
            electron_data = calculate_spatial_metrics(electron_data)

            # Then start the spatial analysis
            spatial_analysis_future = executor.submit(
                analyze_spatial_energy_deposition,
                electron_data,
                args.output_dir,
                args.plot_format,
            )
        else:
            spatial_analysis_future = None
            print(
                "Could not analyze spatial energy deposition: No electron data available"
            )

        # Task 3: Analyze time evolution (can run in parallel)
        time_evolution_future = executor.submit(
            analyze_time_evolution,
            electron_data,
            time_data,
            args.output_dir,
            args.plot_format,
            args.num_threads,
        )

        # Get the results from futures
        end_time = end_time_future.result() if end_time_future else None
        if end_time:
            print(f"Electron effects end at approximately {end_time:.2f} ns")

        # Wait for other tasks to complete
        if spatial_analysis_future:
            spatial_analysis_future.result()

        time_evolution_future.result()

    # Create summary report
    create_summary_report(electron_data, time_data, end_time, args.output_dir)

    print(f"Analysis complete. Results saved to {args.output_dir}")
    return 0


if __name__ == "__main__":
    exit(main())
