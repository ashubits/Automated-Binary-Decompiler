import configparser
import os
import sys
import subprocess
import hashlib
import shutil
import struct

# Load Configuration
config = configparser.ConfigParser()
# The config file is located in the Project-Decompiler directory (parent of scripts/)
config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'config.cfg'))

if not os.path.exists(config_path):
    print(f"[-] ERROR: Configuration file not found at {config_path}")
    sys.exit(1)

config.read(config_path)
config_dir = os.path.dirname(os.path.abspath(config_path))

# Paths from Config (make absolute based on config file location)
def get_abs_path(section, key, fallback=None):
    val = config.get(section, key, fallback=fallback)
    if val:
        return os.path.abspath(os.path.join(config_dir, val))
    return val

SAMPLES_DIR = get_abs_path('Paths', 'samples_dir')
OUTPUT_DIR = get_abs_path('Paths', 'output_dir')
REPORTS_DIR = get_abs_path('Paths', 'reports_dir', fallback=os.path.join(config_dir, 'reports'))
GHIDRA_PATH = get_abs_path('Paths', 'ghidra_path')
SCRIPTS_DIR = get_abs_path('Paths', 'scripts_dir')
TEMP_PROJECT_DIR = get_abs_path('Paths', 'temp_ghidra_dir')
DNSPY_PATH = get_abs_path('Paths', 'dnspy_path')

# Settings from Config
TIMEOUT_MINS = config.getint('Settings', 'timeout_minutes', fallback=10)
TIMEOUT_SECS = TIMEOUT_MINS * 60

ANALYZER_BAT = os.path.join(GHIDRA_PATH, "support", "analyzeHeadless.bat")

def calculate_md5(file_path):
    """Calculates the MD5 hash of a file."""
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest().upper()
    except Exception as e:
        print(f"[-] Error hashing {file_path}: {e}")
        return None

def get_pe_info(file_path):
    """Parses PE header to identify file type without external libraries."""
    try:
        with open(file_path, "rb") as f:
            # Check MZ signature
            if f.read(2) != b"MZ":
                return "Not a PE (No MZ)"
            
            # Get PE header offset
            f.seek(0x3C)
            pe_offset_buf = f.read(4)
            if not pe_offset_buf: return "Invalid PE (No e_lfanew)"
            pe_offset = struct.unpack("<I", pe_offset_buf)[0]
            
            # Check PE signature
            f.seek(pe_offset)
            if f.read(4) != b"PE\0\0":
                return "Not a PE (No Signature)"
            
            # File Header
            # Characteristics at offset 18
            f.seek(pe_offset + 4 + 18)
            characteristics = struct.unpack("<H", f.read(2))[0]
            
            is_dll = (characteristics & 0x2000) != 0
            is_stripped = (characteristics & 0x0200) != 0
            
            # Optional Header
            f.seek(pe_offset + 4 + 20)
            magic = struct.unpack("<H", f.read(2))[0]
            
            # Determine offsets based on PE32 (0x10b) vs PE32+ (0x20b)
            if magic == 0x10B:
                subsystem_offset = pe_offset + 4 + 20 + 68
                clr_dir_offset = pe_offset + 4 + 20 + 208 # DataDirectory index 14
            elif magic == 0x20B:
                subsystem_offset = pe_offset + 4 + 20 + 68
                clr_dir_offset = pe_offset + 4 + 20 + 224 # DataDirectory index 14 for PE32+
            else:
                return f"Unsupported PE Magic: {hex(magic)}"

            # Subsystem
            f.seek(subsystem_offset)
            subsystem = struct.unpack("<H", f.read(2))[0]
            
            # .NET check (CLR Runtime Header in Data Directory 14)
            f.seek(clr_dir_offset)
            dotnet_va = struct.unpack("<I", f.read(4))[0]
            dotnet_size = struct.unpack("<I", f.read(4))[0]
            
            if dotnet_va != 0 and dotnet_size != 0:
                return "PE32 (.NET)"
            
            # Map Subsystem
            name = "PE32" if magic == 0x10B else "PE32+"
            sub_name = ""
            if subsystem == 1: sub_name = "(System)"
            elif subsystem == 2: sub_name = "(GUI)"
            elif subsystem == 3: sub_name = "(Console)"
            else: sub_name = f"(Subsystem:{subsystem})"
            
            if is_dll: sub_name = "(DLL)"
            
            type_str = f"{name} {sub_name}"
            if is_stripped:
                type_str += " [Stripped]"
            
            return type_str
            
    except Exception as e:
        return f"Error: {e}"

def decompile_file(file_path, md5):
    """Calls Ghidra headless analyzer."""
    target_dir = os.path.join(REPORTS_DIR, md5.lower())
    os.makedirs(target_dir, exist_ok=True)
    output_file = os.path.join(target_dir, f"{md5.lower()}.c")
    
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Clean temp project if exists
    if os.path.exists(TEMP_PROJECT_DIR):
        shutil.rmtree(TEMP_PROJECT_DIR, ignore_errors=True)
    os.makedirs(TEMP_PROJECT_DIR, exist_ok=True)
    
    cmd = [
        ANALYZER_BAT,
        TEMP_PROJECT_DIR,
        "TempProj",
        "-import", os.path.abspath(file_path),
        "-scriptPath", SCRIPTS_DIR,
        "-postScript", "DecompileAll.java", os.path.abspath(output_file),
        "-deleteProject"
    ]
    
    print(f"[*] Executing Ghidra for {md5}...", flush=True)
    
    # Environment modification to ensure sufficient memory and prevent pauses
    env = os.environ.copy()
    
    # Optional override for a specific Java version if it exists
    custom_java = r"C:\Program Files\Eclipse Adoptium\jdk-25.0.2.10-hotspot"
    if os.path.exists(custom_java):
        env["JAVA_HOME"] = custom_java
        env["PATH"] = os.path.join(custom_java, "bin") + os.pathsep + env["PATH"]
    
    env["_JAVA_OPTIONS"] = "-Xmx4G -Dcpu.core.limit=2"
    
    try:
        # Use stdin=subprocess.DEVNULL to bypass 'pause' commands in .bat files
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=TIMEOUT_SECS, env=env, stdin=subprocess.DEVNULL)
        if result.returncode == 0:
            print(f"[+] Successfully decompiled to {md5}.c", flush=True)
            return True
        else:
            print(f"[-] Ghidra failed for {md5}. Return code: {result.returncode}", flush=True)
            # Professional Logging
            log_dir = os.path.join(os.path.dirname(OUTPUT_DIR), "logs")
            os.makedirs(log_dir, exist_ok=True)
            log_file = os.path.join(log_dir, f"ghidra_{md5}.log")
            with open(log_file, "w", encoding="utf-8") as f:
                f.write(f"COMMAND: {' '.join(cmd)}\n")
                f.write(f"STDOUT:\n{result.stdout}\n")
                f.write(f"STDERR:\n{result.stderr}\n")
            print(f"    [!] Details saved to {log_file}")
            return False
    except subprocess.TimeoutExpired:
        print(f"[-] Ghidra timed out after {TIMEOUT_MINS} minutes for {md5}. Skipping.", flush=True)
        return False
    except Exception as e:
        print(f"[-] Exception during Ghidra execution: {e}", flush=True)
        return False

def decompile_dotnet(file_path, md5):
    """Calls the external decompile_dotnet.py script for .NET binaries."""
    target_dir = os.path.join(REPORTS_DIR, md5.lower())
    os.makedirs(target_dir, exist_ok=True)
    output_file = os.path.join(target_dir, f"{md5.lower()}.c")
    
    # Ensure output directory exists (though the script does this too, it's safe)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print(f"[*] Calling decompile_dotnet.py for {md5}...", flush=True)
    
    # Use 'python scripts/decompile_dotnet.py <input> <output>'
    cmd = [
        "python",
        os.path.join(SCRIPTS_DIR, "decompile_dotnet.py"),
        os.path.abspath(file_path),
        os.path.abspath(output_file)
    ]
    
    try:
        # We run the script with a timeout from config
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_SECS)
        
        # Log stdout/stderr for transparency
        if result.stdout:
            for line in result.stdout.splitlines():
                print(f"    [dotnet-script] {line.strip()}", flush=True)
        
        if result.returncode == 0:
            if os.path.exists(output_file):
                print(f"[+] Successfully decompiled (external script) to {md5}.c", flush=True)
                return True
            else:
                print(f"[-] External script finished but {md5}.c was not found.", flush=True)
                return False
        else:
            print(f"[-] External script failed for {md5}. Return code: {result.returncode}", flush=True)
            # Professional Logging
            log_dir = os.path.join(os.path.dirname(OUTPUT_DIR), "logs")
            os.makedirs(log_dir, exist_ok=True)
            log_file = os.path.join(log_dir, f"dotnet_{md5}.log")
            with open(log_file, "w", encoding="utf-8") as f:
                f.write(f"COMMAND: {' '.join(cmd)}\n")
                f.write(f"STDOUT:\n{result.stdout}\n")
                f.write(f"STDERR:\n{result.stderr}\n")
            print(f"    [!] Details saved to {log_file}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"[-] External script timed out after {TIMEOUT_MINS} minutes for {md5}. Skipping.", flush=True)
        return False
    except Exception as e:
        print(f"[-] Exception during external script execution: {e}", flush=True)
        return False

def main():
    print("="*60, flush=True)
    print(" Malware Analysis report Decompiler Orchestrator ", flush=True)
    print("="*60, flush=True)

    # Allowed types
    allowed_subsystems = ["(GUI)", "(Console)", "(DLL)", "(System)"]
    
    all_files = [f for f in os.listdir(SAMPLES_DIR) if os.path.isfile(os.path.join(SAMPLES_DIR, f))]
    total_files = len(all_files)
    
    files_processed = 0
    files_skipped_exists = 0
    files_skipped_type = 0
    
    for index, filename in enumerate(all_files):
        try:
            file_path = os.path.join(SAMPLES_DIR, filename)
            if not os.path.exists(file_path):
                print(f"    [!] Skipping {filename}: File no longer exists.", flush=True)
                continue
                
            file_size = os.path.getsize(file_path)
            
            # 1. Identify File Type
            file_type = get_pe_info(file_path)
            
            print(f"[{index+1}/{total_files}] Analyzing: {filename} ({file_size} bytes)", flush=True)
            
            # 2. Calculate MD5
            md5 = calculate_md5(file_path)
            if not md5: continue
            
            # 3. Check if already exists
            output_path = os.path.join(REPORTS_DIR, md5.lower(), f"{md5.lower()}.c")
            if os.path.exists(output_path):
                print(f"    [*] Skipping: Output {md5.lower()}.c already exists.", flush=True)
                files_skipped_exists += 1
                continue

            # 4. Filter Type
            # Only process PE/DLL
            is_pe = "PE32" in file_type or "PE32+" in file_type
            if not is_pe:
                print(f"    [-] Skipping: Not a PE/DLL - {file_type}", flush=True)
                files_skipped_type += 1
                continue
            
            if ".NET" in file_type:
                if decompile_dotnet(file_path, md5):
                    files_processed += 1
            else:
                if decompile_file(file_path, md5):
                    files_processed += 1
        except Exception as e:
            print(f"    [!] Unexpected error processing {filename}: {e}", flush=True)
            continue

    print("\n" + "="*60, flush=True)
    print(f"[*] Analysis Complete", flush=True)
    print(f"    Processed:      {files_processed}", flush=True)
    print(f"    Skipped (Exist): {files_skipped_exists}", flush=True)
    print(f"    Skipped (Type):  {files_skipped_type}", flush=True)
    print("="*60, flush=True)

if __name__ == "__main__":
    main()
