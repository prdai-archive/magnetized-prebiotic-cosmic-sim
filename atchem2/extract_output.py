import shutil
import os

def move_and_rename_csv(field_type):
    source = os.path.join(field_type, "model", "output", "speciesConcentrations.csv")
    destination = os.path.join(field_type, "output.csv")

    if os.path.exists(source):
        shutil.copy(source, destination)
        print(f"[✔] Copied and renamed for: {field_type}")
    else:
        print(f"[✘] File not found: {source}")

def main():
    for folder in ["nofield", "withfield"]:
        move_and_rename_csv(folder)

if __name__ == "__main__":
    main()
