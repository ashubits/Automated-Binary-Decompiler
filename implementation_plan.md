# Filtered Ghidra Decompilation Orchestrator

This plan outlines the creation of a Python script to automate the decompilation of specific PE binaries while ignoring unsupported formats like .NET, archives, and compressed files.

## User Review Required

> [!IMPORTANT]
> Since `pefile` is NOT installed in the environment, I will implement a lightweight PE header parser directly in the script to identify machine types, subsystems, and characteristics without external dependencies. This ensures the script is portable and works in the current environment.

> [!NOTE]
> Detecting "Stripped PE" will be based on the `IMAGE_FILE_DEBUG_STRIPPED` flag (0x0200) in the PE Characteristics field.

## Proposed Changes

### Script Component

#### [NEW] [orchestration_logic.py](file:///c:/Project-Decompiler/scripts/orchestrate_decompile.py)
This script will be the main entry point for the user. It will:
1.  **Scan** `samples/` recursively for files.
2.  **Analyze** each file's header:
    - Verify MZ and PE signatures.
    - Check for **.NET** (COM Descriptor in Data Directories).
    - Identify **Subsystem** (GUI = 2, Console = 3, Native/System = 1).
    - Check **Characteristics** for DLL (0x2000) and Stripped (0x0200).
3.  **Filter**:
    - **Accept**: PE32 GUI, Console, DLL, System, and Stripped.
    - **Reject**: .NET, UPX (section name check), non-PE files.
4.  **MD5 Integration**:
    - Use Python's `hashlib` to get the MD5.
    - Path check: `if os.path.exists(f"output/{md5}.c"): continue`.
5.  **Decompile**:
    - Invoke the existing `scripts/decompile.py` or directly call Ghidra's `analyzeHeadless.bat`.

## Verification Plan

### Automated Tests
- Create a script `test_parser.py` to run the header identification logic against a known set of samples.
- Verify that the MD5 calculation matches the one previously used in `decompile.ps1`.

### Manual Verification
- Run the orchestration script on the `samples/` directory.
- Verify that the console output correctly identifies and skips .NET or UPX files if they exist.
- Confirm that the `output/` directory is populated with `.c` files named by MD5.
