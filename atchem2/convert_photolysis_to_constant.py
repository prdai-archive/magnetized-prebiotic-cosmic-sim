import os

# Define paths
base_dir = "withfield"
input_file = os.path.join(base_dir, "input-photo", "photolysis.config")
output_file = os.path.join(base_dir, "model", "configuration", "photolysisConstant.config")

# Ensure output directory exists
os.makedirs(os.path.dirname(output_file), exist_ok=True)

# Read the photolysis.config file
try:
    with open(input_file, "r") as infile:
        lines = infile.readlines()
except FileNotFoundError:
    print(f"Input file not found: {input_file}")
    exit(1)

# Extract photolysis rates and write in the required format
output_lines = []
j_counter = 1
for line in lines:
    if "=" in line and "+" in line:
        try:
            rate = float(line.strip().split()[-1])
            output_lines.append(f"{j_counter} {rate:.6e} J{j_counter}")
            j_counter += 1
        except ValueError:
            continue

# Save the formatted output
with open(output_file, "w") as outfile:
    outfile.write("\n".join(output_lines))

print(f"Photolysis constants written to: {output_file}")
