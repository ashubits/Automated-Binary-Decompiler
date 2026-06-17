import subprocess
import os
import sys
import argparse
import shutil
import hashlib

import configparser

# Load Configuration
config = configparser.ConfigParser()
# Assuming script is in /scripts, and config in Project-Decompiler/
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
config_path = os.path.join(ROOT_DIR, 'config.cfg')

if not os.path.exists(config_path):
    print(f"[-] ERROR: Configuration file not found at {config_path}")
    sys.exit(1)

config.read(config_path)

try:
    GHIDRA_PATH = config.get('Paths', 'ghidra_path')
    SCRIPTS_DIR = config.get('Paths', 'scripts_dir')
    OUTPUT_DIR = config.get('Paths', 'output_dir')
    PROJECT_DIR = config.get('Paths', 'temp_ghidra_dir')
    ANALYZER_BAT = os.path.join(GHIDRA_PATH, "support", "analyzeHeadless.bat")
    PROJECT_NAME = "AutomatedAnalysis"
except Exception as e:
    print(f"[-] ERROR: Failed to read configuration: {e}")
    sys.exit(1)

def calculate_md5(file_path):
    """Calculates the MD5 hash of a file."""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def run_headless_decompile(binary_path, output_name=None):
    """Orchestrates Ghidra headless analysis."""
    
    if not os.path.exists(binary_path):
        print(f"[-] ERROR: Binary not found: {binary_path}")
        return False

    if not os.path.exists(ANALYZER_BAT):
        print(f"[-] ERROR: Ghidra analyzer NOT found at {ANALYZER_BAT}")
        return False

    # Calculate MD5 for the binary
    md5_hash = calculate_md5(binary_path)
    binary_name = os.path.basename(binary_path)
    
    # Determine output path (default to <md5>.c)
    if not output_name:
        output_name = md5_hash + ".c"
    
    output_path = os.path.abspath(os.path.join(OUTPUT_DIR, output_name))
    
    # Ensure project and output directories exist
    os.makedirs(PROJECT_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print(f"[*] Starting process for: {binary_name}")
    print(f"[*] Output will be: {output_path}")

    # Build the command
    # analyzeHeadless <project_path> <project_name> -import <binary> -scriptPath <scripts_dir> -postScript <jython_script> <output_path> -deleteProject
    
    cmd = [
        ANALYZER_BAT,
        PROJECT_DIR,
        PROJECT_NAME,
        "-import", os.path.abspath(binary_path),
        "-scriptPath", SCRIPTS_DIR,
        "-postScript", "DecompileAll.java", output_path,
        "-deleteProject"
    ]

    print(f"[*] Running command: {' '.join(cmd)}")
    
    # Environment modification to force Java 25 and prevent pauses
    env = os.environ.copy()
    env["JAVA_HOME"] = r"C:\Program Files\Eclipse Adoptium\jdk-25.0.2.10-hotspot"
    env["PATH"] = env["JAVA_HOME"] + r"\bin;" + env["PATH"]
    
    try:
        # Run subprocess and stream output
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',
            bufsize=1,
            env=env,
            stdin=subprocess.DEVNULL # Bypass 'pause' commands in .bat files
        )
        
        for line in process.stdout:
            print(f"  [Ghidra] {line.strip()}")
            
        process.wait()
        
        if process.returncode == 0:
            print(f"[+] SUCCESS! Decompiled code saved to: {output_path}")
            return True
        else:
            print(f"[-] ERROR: Ghidra exited with code {process.returncode}")
            return False
            
    except Exception as e:
        print(f"[-] EXCEPTION: {str(e)}")
        return False
    finally:
        # Cleanup temp project if it still exists (it should be deleted by Ghidra, but just in case)
        if os.path.exists(PROJECT_DIR):
            shutil.rmtree(PROJECT_DIR, ignore_errors=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automate Ghidra decompilation.")
    parser.add_argument("path", help="Path to the binary or directory of binaries to decompile")
    parser.add_argument("-o", "--output", help="Name of the output file (used only for single-file mode)")
    
    args = parser.parse_args()
    
    target_path = args.path
    
    if os.path.isfile(target_path):
        # Single file mode
        run_headless_decompile(target_path, args.output)
    elif os.path.isdir(target_path):
        # Directory mode
        print(f"[*] Processing all files in directory (recursively): {target_path}")
        
        all_files = []
        for root, dirs, files in os.walk(target_path):
            for file in files:
                all_files.append(os.path.join(root, file))
        
        if not all_files:
            print("[-] No files found to process.")
        else:
            for index, file_path in enumerate(all_files):
                print(f"\n[*] Processing file {index+1}/{len(all_files)}: {os.path.relpath(file_path, target_path)}")
                run_headless_decompile(file_path)
    else:
        print(f"[-] ERROR: Path not found: {target_path}")
