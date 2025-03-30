#!/usr/bin/env python3
"""
Script to parse atmospheric parameters from Variations.md and save them in a format
that can be used by the GEANT4 simulation.
"""

import os
import re
import pandas as pd
import numpy as np
import json
from pathlib import Path


def parse_atmospheric_table(md_path):
    """Parse atmospheric data from Variations.md markdown file"""
    with open(md_path, "r") as f:
        content = f.read()

    # Extract the atmospheric table section
    atmo_section = re.search(
        r"\[Atmospheric pressure, density and temperature\].*?\n\|.*?\|.*?\|.*?\|.*?\|(.*?)(?:\n\n|$)",
        content,
        re.DOTALL,
    )

    if not atmo_section:
        raise ValueError("Could not find atmospheric data table in Variations.md")

    # Extract table rows
    rows = atmo_section.group(1).strip().split("\n")

    # Parse table rows to extract data
    data = []
    for row in rows:
        # Clean up the row and remove markdown formatting
        row = re.sub(r"\[|\]|{\.underline}", "", row)

        # Split the row by pipes and clean up each cell
        cells = [cell.strip() for cell in row.split("|") if cell.strip()]

        if (
            len(cells) >= 4
        ):  # We expect at least 4 columns (altitude, temp, pressure, density)
            try:
                altitude = float(cells[0])
                temperature = float(re.search(r"-?[\d.]+", cells[1]).group(0))
                pressure = float(cells[2]) if cells[2] else None
                density = float(cells[3]) if cells[3] else None

                data.append(
                    {
                        "altitude": altitude,  # km
                        "temperature": temperature + 273.15,  # Convert to Kelvin
                        "pressure": pressure,  # kPa
                        "density": density,  # kg/m³
                    }
                )
            except (ValueError, AttributeError) as e:
                print(f"Warning: Could not parse row: {row}, Error: {e}")

    return data


def parse_cosmic_ray_data(md_path):
    """Parse cosmic ray data from Variations.md markdown file"""
    with open(md_path, "r") as f:
        content = f.read()

    # Extract energy ranges
    energy_section = re.search(
        r"\[Energy range of cosmic rays\].*?\n\|.*?\|.*?\|(.*?)(?:\n\n|$)",
        content,
        re.DOTALL,
    )

    # Extract flux densities
    flux_section = re.search(
        r"\[cosmic ray flux densities for prebiotic Earth\].*?\n\|.*?\|.*?\|(.*?)(?:\n\n|$)",
        content,
        re.DOTALL,
    )

    energy_data = {}
    flux_data = {}

    if energy_section:
        rows = energy_section.group(1).strip().split("\n")
        for row in rows:
            row = re.sub(r"\[|\]|{\.underline}", "", row)
            cells = [cell.strip() for cell in row.split("|") if cell.strip()]
            if len(cells) >= 2:
                source = cells[0]
                energy_range = cells[1]
                # Parse energy range values
                match = re.search(r"([\d.]+)\s*GeV\s*-\s*([\d.]+)\s*GeV", energy_range)
                if match:
                    min_energy = float(match.group(1))
                    max_energy = float(match.group(2))
                    energy_data[source] = {
                        "min_energy": min_energy,  # GeV
                        "max_energy": max_energy,  # GeV
                    }

    if flux_section:
        rows = flux_section.group(1).strip().split("\n")
        for row in rows:
            row = re.sub(r"\[|\]|{\.underline}", "", row)
            cells = [cell.strip() for cell in row.split("|") if cell.strip()]
            if len(cells) >= 2:
                source = cells[0]
                flux_str = cells[1]
                # Parse flux value
                match = re.search(r"~?([\d.]+)\s*particles/cm²/s", flux_str)
                if match:
                    flux = float(match.group(1))
                    flux_data[source] = flux  # particles/cm²/s

    return {"energy_ranges": energy_data, "flux_densities": flux_data}


def main():
    """Main function"""
    script_dir = Path(os.path.dirname(os.path.abspath(__file__)))
    project_dir = script_dir.parent
    variations_md = project_dir / "archive" / "Variations.md"
    output_dir = project_dir / "data"

    # Create output directory if it doesn't exist
    output_dir.mkdir(exist_ok=True)

    # Parse atmospheric data
    try:
        atmo_data = parse_atmospheric_table(variations_md)
        if atmo_data:
            # Save to CSV for easy loading
            atmo_df = pd.DataFrame(atmo_data)
            atmo_df.to_csv(output_dir / "atmospheric_parameters.csv", index=False)
            print(
                f"Saved atmospheric parameters to {output_dir / 'atmospheric_parameters.csv'}"
            )

            # Also save as JSON for easy loading in C++ code
            with open(output_dir / "atmospheric_parameters.json", "w") as f:
                json.dump(atmo_data, f, indent=2)
            print(
                f"Saved atmospheric parameters to {output_dir / 'atmospheric_parameters.json'}"
            )
        else:
            print("No atmospheric data found")
    except Exception as e:
        print(f"Error parsing atmospheric data: {e}")

    # Parse cosmic ray data
    try:
        cosmic_ray_data = parse_cosmic_ray_data(variations_md)
        if cosmic_ray_data:
            # Save to JSON
            with open(output_dir / "cosmic_ray_parameters.json", "w") as f:
                json.dump(cosmic_ray_data, f, indent=2)
            print(
                f"Saved cosmic ray parameters to {output_dir / 'cosmic_ray_parameters.json'}"
            )
        else:
            print("No cosmic ray data found")
    except Exception as e:
        print(f"Error parsing cosmic ray data: {e}")


if __name__ == "__main__":
    main()
