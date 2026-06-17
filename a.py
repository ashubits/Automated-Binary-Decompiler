import pandas as pd
import os

# 1. Define your list of processed hashes
# (Copied from your provided text, cleaned to be a simple set of strings)
processed_hashes_raw = """
018CB8A80FB37B5BC93577BE1A4537F2 739522FF1BB4B338832A3E0703A05FFE D359C319165CAA9DFBE6B78C83B58D60
055EB2A4DF678C114D42706D3CE97AF7 749ED7635492A5CA669798564D8B0350 D3FC3D0AD612EE6F43DF58F01D7323CE
... (paste the full block here) ...
"""

# Clean the raw string into a set of uppercase MD5s
processed_hashes = set(processed_hashes_raw.replace('\n', ' ').split())

# 2. Paths
input_csv = r"C:\Project-Decompiler\file_triage_report.csv"
output_csv = r"C:\Project-Decompiler\file_triage_report_v2.csv"

def update_report():
    if not os.path.exists(input_csv):
        print(f"[!] Error: {input_csv} not found. Run the triage script first.")
        return

    print(f"[*] Loading report: {input_csv}")
    df = pd.read_csv(input_csv)

    # 3. Logic: Add "Output" column
    # We convert the CSV's MD5 column to uppercase to ensure a perfect match
    def check_processed(md5_val):
        if str(md5_val).upper() in processed_hashes:
            return "Exists"
        return "Missing"

    df['Output'] = df['MD5'].apply(check_processed)

    # 4. Save the updated CSV
    df.to_csv(output_csv, index=False)
    
    # 5. Print a quick progress report
    counts = df['Output'].value_counts()
    print("\n--- Processing Status ---")
    print(counts)
    print(f"\n[+] Updated report saved to: {output_csv}")

if __name__ == "__main__":
    update_report()