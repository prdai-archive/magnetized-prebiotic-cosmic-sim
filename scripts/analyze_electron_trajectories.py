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
        key in data and data[key] is not None for key in ["init_x", "init_y", "init_z"]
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

                    # Bin ionization by depth (z)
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


def plot_electron_end_positions(nofield_data, withfield_data, output_dir):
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
    """
    if nofield_data is None or withfield_data is None:
        print("Error: Missing electron data for comparison")
        return

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # 3D scatter plot of end positions
    fig = plt.figure(figsize=(15, 12))
    ax1 = fig.add_subplot(221, projection="3d")
    ax1.scatter(
        nofield_data["end_x"],
        nofield_data["end_y"],
        nofield_data["end_z"],
        alpha=0.5,
        s=1,
        label="No Field",
    )
    ax1.set_xlabel("X (mm)")
    ax1.set_ylabel("Y (mm)")
    ax1.set_zlabel("Z (Altitude, mm)")
    ax1.set_title("Electron End Positions - No Magnetic Field")

    ax2 = fig.add_subplot(222, projection="3d")
    ax2.scatter(
        withfield_data["end_x"],
        withfield_data["end_y"],
        withfield_data["end_z"],
        alpha=0.5,
        s=1,
        color="red",
        label="With Field",
    )
    ax2.set_xlabel("X (mm)")
    ax2.set_ylabel("Y (mm)")
    ax2.set_zlabel("Z (Altitude, mm)")
    ax2.set_title("Electron End Positions - With Magnetic Field")

    # 2D histogram of radial distribution vs altitude
    ax3 = fig.add_subplot(223)
    # Calculate radial distance for no field
    r_nofield = np.sqrt(nofield_data["end_x"] ** 2 + nofield_data["end_y"] ** 2)
    h_nofield = ax3.hist2d(
        r_nofield,
        nofield_data["end_z"],
        bins=[50, 50],
        norm=colors.LogNorm(),
        cmap="Blues",
    )
    plt.colorbar(h_nofield[3], ax=ax3, label="Counts")
    ax3.set_xlabel("Radial Distance from Axis (mm)")
    ax3.set_ylabel("Altitude (mm)")
    ax3.set_title("Radial Distribution vs Altitude - No Field")

    ax4 = fig.add_subplot(224)
    # Calculate radial distance for with field
    r_withfield = np.sqrt(withfield_data["end_x"] ** 2 + withfield_data["end_y"] ** 2)
    h_withfield = ax4.hist2d(
        r_withfield,
        withfield_data["end_z"],
        bins=[50, 50],
        norm=colors.LogNorm(),
        cmap="Reds",
    )
    plt.colorbar(h_withfield[3], ax=ax4, label="Counts")
    ax4.set_xlabel("Radial Distance from Axis (mm)")
    ax4.set_ylabel("Altitude (mm)")
    ax4.set_title("Radial Distribution vs Altitude - With Field")

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "electron_end_positions.png"), dpi=300)
    plt.close(fig)

    # Plot radial distribution comparison
    fig, ax = plt.subplots(figsize=(10, 6))
    bins = np.linspace(0, np.max([np.max(r_nofield), np.max(r_withfield)]), 100)
    ax.hist(r_nofield, bins=bins, alpha=0.5, label="No Field", density=True)
    ax.hist(r_withfield, bins=bins, alpha=0.5, label="With Field", density=True)
    ax.set_xlabel("Radial Distance from Beam Axis (mm)")
    ax.set_ylabel("Normalized Frequency")
    ax.set_title("Radial Distribution Comparison")
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "radial_distribution_comparison.png"), dpi=300)
    plt.close(fig)

    # Plot altitude distribution comparison
    fig, ax = plt.subplots(figsize=(10, 6))
    bins = np.linspace(
        min(np.min(nofield_data["end_z"]), np.min(withfield_data["end_z"])),
        max(np.max(nofield_data["end_z"]), np.max(withfield_data["end_z"])),
        100,
    )
    ax.hist(nofield_data["end_z"], bins=bins, alpha=0.5, label="No Field", density=True)
    ax.hist(
        withfield_data["end_z"], bins=bins, alpha=0.5, label="With Field", density=True
    )
    ax.set_xlabel("Altitude (mm)")
    ax.set_ylabel("Normalized Frequency")
    ax.set_title("Altitude Distribution Comparison")
    ax.legend()
    plt.tight_layout()
    plt.savefig(
        os.path.join(output_dir, "altitude_distribution_comparison.png"), dpi=300
    )
    plt.close(fig)


def correlate_with_ionization(electron_data, ion_data, is_magnetic_field, output_dir):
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
    """
    if electron_data is None or ion_data is None:
        print("Error: Missing data for correlation analysis")
        return

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Calculate electron density by altitude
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
            "electron_ionization_correlation_withfield.png"
            if is_magnetic_field
            else "electron_ionization_correlation_nofield.png"
        )
        plt.savefig(os.path.join(output_dir, filename), dpi=300)
        plt.close(fig)

    # Create density scatter plot
    if "radial_displacement" in electron_data:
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

        field_label = (
            "With Magnetic Field" if is_magnetic_field else "No Magnetic Field"
        )
        ax.set_title(f"Electron Distribution - {field_label}")

        plt.tight_layout()
        filename = (
            "electron_distribution_withfield.png"
            if is_magnetic_field
            else "electron_distribution_nofield.png"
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

    stats = {}

    # Calculate radial distances
    r_nofield = np.sqrt(nofield_data["end_x"] ** 2 + nofield_data["end_y"] ** 2)
    r_withfield = np.sqrt(withfield_data["end_x"] ** 2 + withfield_data["end_y"] ** 2)

    # Perform statistical tests
    # Two-sample Kolmogorov-Smirnov test for distribution difference
    ks_stat_r, ks_pval_r = stats.ks_2samp(r_nofield, r_withfield)
    ks_stat_z, ks_pval_z = stats.ks_2samp(
        nofield_data["end_z"], withfield_data["end_z"]
    )

    stats["radial_distribution"] = {
        "ks_statistic": ks_stat_r,
        "ks_pvalue": ks_pval_r,
        "nofield_mean": np.mean(r_nofield),
        "nofield_std": np.std(r_nofield),
        "withfield_mean": np.mean(r_withfield),
        "withfield_std": np.std(r_withfield),
        "percent_change": (np.mean(r_withfield) - np.mean(r_nofield))
        / np.mean(r_nofield)
        * 100,
    }

    stats["altitude_distribution"] = {
        "ks_statistic": ks_stat_z,
        "ks_pvalue": ks_pval_z,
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

    # Calculate confinement metrics
    stats["confinement"] = {
        "nofield_radial_95percentile": np.percentile(r_nofield, 95),
        "withfield_radial_95percentile": np.percentile(r_withfield, 95),
        "confinement_factor": np.percentile(r_nofield, 95)
        / np.percentile(r_withfield, 95),
    }

    return stats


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
        "--nofield-electron",
        required=True,
        help="Electron data file without magnetic field (.root or .csv)",
    )
    parser.add_argument(
        "--withfield-electron",
        required=True,
        help="Electron data file with magnetic field (.root or .csv)",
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
    args = parser.parse_args()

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
    nofield_data["radial_displacement"] = np.sqrt(
        nofield_data["end_x"] ** 2 + nofield_data["end_y"] ** 2
    )
    withfield_data["radial_displacement"] = np.sqrt(
        withfield_data["end_x"] ** 2 + withfield_data["end_y"] ** 2
    )

    # Calculate statistics
    print("Calculating trajectory statistics...")
    stats = calculate_trajectory_statistics(nofield_data, withfield_data)

    # Generate plots
    print("Generating comparative plots...")
    plot_electron_end_positions(nofield_data, withfield_data, args.output_dir)

    # Read ionization data if provided
    if args.nofield_ion:
        print("Reading ionization data without magnetic field...")
        nofield_ion = read_ionization_data(args.nofield_ion)
        if nofield_ion is not None:
            print("Correlating electron distribution with ionization (no field)...")
            correlate_with_ionization(nofield_data, nofield_ion, False, args.output_dir)

    if args.withfield_ion:
        print("Reading ionization data with magnetic field...")
        withfield_ion = read_ionization_data(args.withfield_ion)
        if withfield_ion is not None:
            print("Correlating electron distribution with ionization (with field)...")
            correlate_with_ionization(
                withfield_data, withfield_ion, True, args.output_dir
            )

    # Generate summary report
    print("Generating summary report...")
    generate_summary_report(stats, args.output_dir)

    print(f"Analysis complete. Results saved to {args.output_dir}/")
    return 0


if __name__ == "__main__":
    exit(main())
