import pandas as pd

def convert_species_output_to_csv(input_file, output_file):
    with open(input_file, 'r') as f:
        lines = f.readlines()

    # Skip comment lines and extract headers
    data_start = 0
    for i, line in enumerate(lines):
        if not line.startswith('#'):
            data_start = i
            break

    # Attempt to get headers from previous line if available
    header_line = lines[data_start - 1] if data_start > 0 else None
    headers = header_line.lstrip('#').split() if header_line else None

    # Read data into a DataFrame
    df = pd.read_csv(
        input_file,
        delim_whitespace=True,
        skiprows=data_start,
        names=headers if headers else None
    )

    # Save as CSV
    df.to_csv(output_file, index=False)
    print(f"✅ Saved CSV: {output_file}")

# Example usage
convert_species_output_to_csv(
    "model/output/speciesConcentrations.output",
    "model/output/speciesConcentrations.csv"
)
