import os
import sys
import hashlib
import shutil
import subprocess
from pathlib import Path

import configparser

# --- Configuration Loader ---
config = configparser.ConfigParser()
# Assuming script is in Project-Decompiler/scripts, and config in Project-Decompiler/
config_path = Path(__file__).parent.parent / 'config.cfg'

if not config_path.exists():
    print(f"[!] ERROR: Configuration file not found at {config_path}")
    sys.exit(1)

config.read(config_path)
config_dir = config_path.parent

def get_abs_path(section, key, fallback=None):
    val = config.get(section, key, fallback=fallback)
    if val:
        return Path(config_dir) / val
    return Path(fallback) if fallback else None

try:
    DNSPY_PATH = str(get_abs_path('Paths', 'dnspy_path'))
    BASE_DIR = config_dir
    TEMP_DIR = get_abs_path('Paths', 'temp_dnspy_dir', fallback=str(ROOT_DIR / "temp"))
    OUTPUT_DIR = get_abs_path('Paths', 'output_dir', fallback=str(ROOT_DIR / "output"))
except Exception as e:
    print(f"[!] ERROR: Failed to read configuration: {e}")
    sys.exit(1)

def get_md5(file_path):
    """Calculate MD5 hash of the input file for naming."""
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
    except Exception as e:
        print(f"[!] ERROR: Could not calculate MD5: {e}")
        return "unknown_md5"
    return hash_md5.hexdigest()

def decompile_file(input_path_str, manual_output_path=None):
    # 1. Path Validation & Setup
    input_path = Path(input_path_str).resolve()
    print(f"\n[DEBUG] Target Path: {input_path}")
    
    if not input_path.exists():
        print(f"[!] ERROR: Input file does not exist at {input_path}")
        return

    file_hash = get_md5(input_path)
    # Unique folder per hash to avoid collisions during parallel runs
    specific_temp_folder = TEMP_DIR / f"{file_hash}_project"
    
    if manual_output_path:
        final_output_file = Path(manual_output_path).resolve()
    else:
        final_output_file = OUTPUT_DIR / f"{file_hash}.cs"

    print(f"[DEBUG] Computed MD5: {file_hash}")
    print(f"[DEBUG] Temp Folder: {specific_temp_folder}")
    print(f"[DEBUG] Output File: {final_output_file}")

    # Ensure environment is clean
    try:
        TEMP_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        if specific_temp_folder.exists():
            print(f"[DEBUG] Cleaning existing temp folder...")
            shutil.rmtree(specific_temp_folder)
    except Exception as e:
        print(f"[!] ERROR: Failed to prepare directories: {e}")
        return

    # 2. Run dnSpy.Console
    # Updated Syntax: dnSpy.Console.exe -o [outdir] [inputfile]
    print(f"[*] Launching dnSpy.Console for {input_path.name}...")
    
    cmd = [
        DNSPY_PATH,
        "-o", str(specific_temp_folder),
        str(input_path)
    ]

    try:
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            encoding='utf-8', 
            errors='replace'
        )

        if result.returncode != 0:
            print("-" * 50)
            print(f"[!] dnSpy FAILED with Exit Code: {result.returncode}")
            print(f"[DEBUG] STDOUT: {result.stdout.strip()}")
            print(f"[DEBUG] STDERR: {result.stderr.strip()}")
            print("-" * 50)
            return
        else:
            print("[+] dnSpy execution successful.")

    except FileNotFoundError:
        print(f"[!] ERROR: Could not find dnSpy.Console.exe at {DNSPY_PATH}")
        return
    except Exception as e:
        print(f"[!] ERROR: Unexpected subprocess crash: {e}")
        return

    # 3. Aggregation Logic
    if not specific_temp_folder.exists():
        print(f"[!] ERROR: Output folder was not created. File may not be a .NET assembly.")
        return

    print(f"[*] Aggregating .cs files into {final_output_file.name}...")
    files_found = 0
    
    try:
        with open(final_output_file, "w", encoding="utf-8", errors="replace") as outfile:
            for root, _, files in os.walk(specific_temp_folder):
                for file in files:
                    if file.endswith(".cs"):
                        files_found += 1
                        file_path = Path(root) / file
                        # Get path relative to the temp folder for the comment header
                        rel_path = file_path.relative_to(specific_temp_folder)
                        
                        outfile.write(f"\n// File: {rel_path}\n")
                        outfile.write("// " + ("=" * 60) + "\n")
                        
                        with open(file_path, "r", encoding="utf-8", errors="replace") as infile:
                            outfile.write(infile.read())
                            outfile.write("\n")
        
        if files_found > 0:
            print(f"[+] Success! Merged {files_found} source files.")
        else:
            print(f"[!] Warning: No .cs files were found to merge.")

    except Exception as e:
        print(f"[!] ERROR during file aggregation: {e}")
    
    # 4. Final Cleanup
    finally:
        if specific_temp_folder.exists():
            try:
                shutil.rmtree(specific_temp_folder)
                print(f"[DEBUG] Cleanup complete: Removed temp project folder.")
            except Exception as e:
                print(f"[DEBUG] Cleanup warning: Could not delete temp folder: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python decompile_dotnet.py <path_to_file> [output_path]")
    elif len(sys.argv) == 2:
        decompile_file(sys.argv[1])
    else:
        decompile_file(sys.argv[1], sys.argv[2])