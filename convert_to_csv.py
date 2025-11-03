import os
import json
import csv

# Set your input and output paths
input_folder = "meter_data"  # Replace with your actual path
output_file = "combined_output.csv"

# Utility to flatten nested JSON
def flatten_json(y, parent_key='', sep='.'):
    items = []
    for k, v in y.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_json(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)

# Collect all rows and fieldnames
all_data = []
fieldnames = set()

for filename in os.listdir(input_folder):
    if filename.endswith(".txt"):
        filepath = os.path.join(input_folder, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            try:
                json_obj = json.loads(f.read())
                flat_json = flatten_json(json_obj)
                all_data.append(flat_json)
                fieldnames.update(flat_json.keys())
            except json.JSONDecodeError as e:
                print(f"Error decoding {filename}: {e}")

# Write to CSV
with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.DictWriter(csvfile, fieldnames=sorted(fieldnames))
    writer.writeheader()
    for row in all_data:
        writer.writerow(row)

print(f"Successfully combined {len(all_data)} JSON files into '{output_file}'.")
