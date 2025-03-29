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


def analyze_spatial_energy_deposition(electron_data, output_dir):
    """
    Analyze the spatial distribution of energy deposition by electrons.

    Args:
        electron_data: DataFrame with electron trajectory data
        output_dir: Directory to save output figures
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Calculate midpoint positions for each electron track
    if all(
        col in electron_data.columns
        for col in ["initX", "initY", "initZ", "endX", "endY", "endZ"]
    ):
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
        plt.savefig(os.path.join(output_dir, "energy_deposition_xy.png"), dpi=300)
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
        plt.savefig(os.path.join(output_dir, "energy_deposition_xz.png"), dpi=300)
        plt.close()

        # Radial distribution vs altitude
        if "midZ" in electron_data.columns:
            electron_data["radial_pos"] = np.sqrt(
                electron_data["midX"] ** 2 + electron_data["midY"] ** 2
            )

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
                os.path.join(output_dir, "energy_deposition_radial.png"), dpi=300
            )
            plt.close()


def analyze_time_evolution(electron_data, time_data, output_dir):
    """
    Analyze the time evolution of electron effects.

    Args:
        electron_data: DataFrame with electron trajectory data
        time_data: DataFrame with time-based electron data
        output_dir: Directory to save output figures
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Analyze time distribution of electrons
    if (
        electron_data is not None
        and "startTime" in electron_data.columns
        and "endTime" in electron_data.columns
    ):
        # Plot electron lifetime distribution
        electron_data["lifetime"] = (
            electron_data["endTime"] - electron_data["startTime"]
        )

        plt.figure(figsize=(10, 6))
        plt.hist(electron_data["lifetime"], bins=50, alpha=0.7)
        plt.xlabel("Electron Lifetime (ns)")
        plt.ylabel("Count")
        plt.title("Electron Lifetime Distribution")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, "electron_lifetime_dist.png"), dpi=300)
        plt.close()

        # Plot electron end time distribution
        plt.figure(figsize=(10, 6))
        plt.hist(electron_data["endTime"], bins=50, alpha=0.7)
        plt.xlabel("Electron End Time (ns)")
        plt.ylabel("Count")
        plt.title("Electron End Time Distribution")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, "electron_end_time_dist.png"), dpi=300)
        plt.close()

    # Analyze energy vs. time
    if (
        electron_data is not None
        and "energy" in electron_data.columns
        and "endTime" in electron_data.columns
    ):
        plt.figure(figsize=(10, 6))
        plt.scatter(electron_data["endTime"], electron_data["energy"], alpha=0.5, s=2)
        plt.xlabel("Time (ns)")
        plt.ylabel("Electron Energy (keV)")
        plt.title("Electron Energy vs. Time")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, "electron_energy_vs_time.png"), dpi=300)
        plt.close()

    # Plot time-based electron activity data
    if time_data is not None:
        # Sort by time
        time_data = time_data.sort_values("Time_ns")

        # Plot active electrons vs time
        if "ElectronsActive" in time_data.columns:
            plt.figure(figsize=(12, 6))
            plt.plot(
                time_data["Time_ns"], time_data["ElectronsActive"], "-o", markersize=3
            )
            plt.xlabel("Time (ns)")
            plt.ylabel("Active Electrons")
            plt.title("Number of Active Electrons vs. Time")
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(
                os.path.join(output_dir, "active_electrons_vs_time.png"), dpi=300
            )
            plt.close()

        # Plot energy deposition rate vs time
        if "InstantEdep_keV" in time_data.columns:
            plt.figure(figsize=(12, 6))
            plt.plot(
                time_data["Time_ns"], time_data["InstantEdep_keV"], "-o", markersize=3
            )
            plt.xlabel("Time (ns)")
            plt.ylabel("Energy Deposition Rate (keV/ns)")
            plt.title("Electron Energy Deposition Rate vs. Time")
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, "energy_deposition_rate.png"), dpi=300)
            plt.close()

        # Plot cumulative energy deposition
        if "CumulativeEdep_keV" in time_data.columns:
            plt.figure(figsize=(12, 6))
            plt.plot(time_data["Time_ns"], time_data["CumulativeEdep_keV"], "-")
            plt.xlabel("Time (ns)")
            plt.ylabel("Cumulative Energy Deposition (keV)")
            plt.title("Cumulative Electron Energy Deposition vs. Time")
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(
                os.path.join(output_dir, "cumulative_energy_deposition.png"), dpi=300
            )
            plt.close()
    else:
        # Create an empty placeholder file if no time data available
        with open(os.path.join(output_dir, "no_time_data.txt"), "w") as f:
            f.write("No time-based electron data was available for analysis.\n")
            f.write(
                "This could be because the ROOT file didn't contain the necessary data,\n"
            )
            f.write(
                "or because the GEANT4 simulation didn't produce time-resolved data.\n"
            )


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

        f.write(f"Electron effects end time: {end_time:.2f} ns\n\n")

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
    args = parser.parse_args()

    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)

    # Read electron time data
    time_data = read_electron_time_data(args.input)

    # Read electron trajectory data
    electron_data = read_electron_data(args.input)

    # Determine when electron effects end
    if time_data is not None:
        end_time = determine_electron_end_time(time_data)
        print(f"Electron effects end at approximately {end_time:.2f} ns")
    else:
        end_time = None
        print("Could not determine electron effects end time: No time data available")

    # Analyze spatial energy deposition
    if electron_data is not None:
        analyze_spatial_energy_deposition(electron_data, args.output_dir)
    else:
        print("Could not analyze spatial energy deposition: No electron data available")

    # Analyze time evolution
    analyze_time_evolution(electron_data, time_data, args.output_dir)

    # Create summary report
    create_summary_report(electron_data, time_data, end_time, args.output_dir)

    print(f"Analysis complete. Results saved to {args.output_dir}")

    return 0


if __name__ == "__main__":
    exit(main())
