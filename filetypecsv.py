import os
import hashlib
import magic
import pandas as pd

# Configuration
SAMPLES_DIR = r"C:\Project-Decompiler\samples"
OUTPUT_CSV = r"C:\Project-Decompiler\file_triage_report.csv"

def get_md5(file_path):
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception:
        return "ERROR"

def categorize_file(description):
    desc = description.lower()
    
    # 1. Check for Archives
    if any(x in desc for x in ['zip archive', 'rar archive', '7-zip', 'gzip']):
        return "Archive (Extract First)"
    
    # 2. Check for .NET
    if "mono/.net assembly" in desc:
        return "PE32 (.NET - Use dnSpy)"
    
    # 3. Check for UPX/Compressed
    if "upx compressed" in desc:
        return "Compressed (UPX - Unpack First)"
    
    # 4. Native PE32 Logic
    if "pe32" in desc or "pe32+" in desc:
        if "stripped" in desc:
            return "Stripped PE (Partial Support)"
        if "dll" in desc:
            return "PE32 (DLL - Native Support)"
        if "system file" in desc:
            return "PE32 (System - Native Support)"
        return "PE32 (GUI/Console - Native Support)"
    
    # 5. Non-Executables
    return "Non-Executable (Discard)"

def main():
    file_data = []
    
    print(f"[*] Scanning directory: {SAMPLES_DIR}")
    
    for filename in os.listdir(SAMPLES_DIR):
        file_path = os.path.join(SAMPLES_DIR, filename)
        
        if os.path.isfile(file_path):
            # 1. Get Metadata
            size_mb = round(os.path.getsize(file_path) / (1024 * 1024), 2)
            md5_val = get_md5(file_path)
            
            # 2. Get File Type via Magic
            try:
                raw_type = magic.from_file(file_path)
                category = categorize_file(raw_type)
            except Exception as e:
                category = "Error Identifying"
                raw_type = str(e)

            file_data.append({
                "MD5": md5_val,
                "FileName": filename,
                "FileType": category,
                "RawDescription": raw_type,
                "Size_MB": size_mb
            })

    # 3. Process with Pandas
    df = pd.DataFrame(file_data)
    
    # Sort by FileType as requested
    df = df.sort_values(by="FileType")
    
    # 4. Save to CSV
    df.to_csv(OUTPUT_CSV, index=False)
    
    # 5. Print Summary Counts
    print("\n--- Triage Summary ---")
    print(df["FileType"].value_counts())
    print(f"\n[+] Full report saved to: {OUTPUT_CSV}")

if __name__ == "__main__":
    main()