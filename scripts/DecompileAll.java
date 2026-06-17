// Decompile all functions to a C file
// @category Analysis
// @author Malware Analysis report

import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.util.task.ConsoleTaskMonitor;

import java.io.File;
import java.io.PrintWriter;
import java.util.Date;

/**
 * Ghidra Headless Script: DecompileAll
 * Iterates through all functions in the current program and saves the decompiled C code to a file.
 * Compatible with Ghidra 12.0.4.
 */
public class DecompileAll extends GhidraScript {

    @Override
    public void run() throws Exception {
        // 1. Initialize Decompiler Interface
        DecompInterface decomp = new DecompInterface();
        
        // Optimize for headless performance
        decomp.setOptions(new ghidra.app.decompiler.DecompileOptions());
        
        if (!decomp.openProgram(currentProgram)) {
            printerr("[-] ERROR: Decompiler failed to open program: " + currentProgram.getName());
            return;
        }

        // 2. Parse Output Path from Arguments
        String[] args = getScriptArgs();
        String outputPath;
        if (args.length > 0) {
            outputPath = args[0];
        } else {
            // Default fallback if no path provided
            outputPath = "output/" + currentProgram.getName() + ".c";
        }

        println("[*] Starting decompilation of: " + currentProgram.getName());
        println("[*] Target output path: " + outputPath);

        // 3. Prepare Output Directory
        File outputFile = new File(outputPath);
        File parentDir = outputFile.getParentFile();
        if (parentDir != null && !parentDir.exists()) {
            if (parentDir.mkdirs()) {
                println("[*] Created output directory: " + parentDir.getAbsolutePath());
            }
        }

        // 4. Statistics Tracking
        int successCount = 0;
        int failCount = 0;
        int totalFunctions = (int) currentProgram.getFunctionManager().getFunctionCount();
        println("[*] Found " + totalFunctions + " functions to process.");

        // 5. Execution Loop
        try (PrintWriter writer = new PrintWriter(outputFile)) {
            // Write Header
            writer.println("/************************************************************");
            writer.println(" * Decompiled by Ghidra 12.0.4 Headless");
            writer.println(" * Program: " + currentProgram.getName());
            writer.println(" * Base Address: " + currentProgram.getImageBase());
            writer.println(" * Date: " + new Date().toString());
            writer.println(" ************************************************************/\n");

            FunctionIterator iter = currentProgram.getFunctionManager().getFunctions(true);
            int currentIdx = 0;

            while (iter.hasNext() && !monitor.isCancelled()) {
                currentIdx++;
                Function func = iter.next();
                
                // Log progress to console
                println(String.format("[%d/%d] Decompiling: %s @ %s", 
                        currentIdx, totalFunctions, func.getName(), func.getEntryPoint()));

                // Perform decompilation with a 60-second timeout per function
                DecompileResults results = decomp.decompileFunction(func, 60, monitor);

                if (results != null && results.decompileCompleted()) {
                    // Success
                    writer.println("//" + "-".repeat(20));
                    writer.println("// Function: " + func.getName() + " @ " + func.getEntryPoint().toString());
                    writer.println("//" + "-".repeat(20));
                    
                    String cCode = results.getDecompiledFunction().getC();
                    if (cCode != null && !cCode.isEmpty()) {
                        writer.println(cCode);
                    } else {
                        writer.println("// [Warning] Decompilation succeeded but returned empty C code.");
                    }
                    writer.println();
                    successCount++;
                } else {
                    // Failure Handling
                    String error = (results != null) ? results.getErrorMessage() : "Unknown Error (Null Results)";
                    printerr("    [!] FAILED: " + func.getName() + " -> " + error);
                    
                    writer.println("//" + "!".repeat(20));
                    writer.println("// FAILED to decompile: " + func.getName() + " @ " + func.getEntryPoint().toString());
                    writer.println("// Reason: " + error);
                    writer.println("//" + "!".repeat(20) + "\n");
                    failCount++;
                }
            }
            writer.flush();
        } catch (Exception e) {
            printerr("[-] FATAL ERROR writing to output file: " + e.getMessage());
            throw e; 
        } finally {
            decomp.dispose(); // Cleanup decompiler resources
        }
        
        // 6. Final Summary
        println("========================================");
        println("[*] Decompilation Summary: " + currentProgram.getName());
        println("    Total Functions: " + totalFunctions);
        println("    Successfully Decompiled: " + successCount);
        println("    Failed:                  " + failCount);
        println("[*] Result saved to: " + outputFile.getAbsolutePath());
        println("========================================");
    }
}
