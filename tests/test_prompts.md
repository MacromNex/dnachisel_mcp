# Step 7: MCP Integration Test Prompts

This file contains comprehensive test prompts for validating the DnaChisel MCP server integration with Claude Code.

## Tool Discovery Tests

### Prompt 1: List All Tools
"What MCP tools are available from DnaChisel? Give me a brief description of each tool and categorize them by their purpose."

**Expected**: Should list all 14 tools:
- Job management: get_job_status, get_job_result, get_job_log, cancel_job, list_jobs
- Sync tools: remove_restriction_sites, optimize_gc_content, apply_manufacturing_constraints
- Submit tools: submit_codon_optimization, submit_comprehensive_optimization
- Batch tools: submit_batch_restriction_site_removal, submit_batch_gc_optimization
- Utility tools: validate_dna_sequence, get_optimization_presets

### Prompt 2: Tool Details
"Explain how to use the remove_restriction_sites tool, including all parameters and what it returns."

**Expected**: Detailed parameter explanation and return format

## Sync Tool Tests (Fast Operations < 10 min)

### Prompt 3: Basic Restriction Site Removal
"Use the remove_restriction_sites tool with input_file='examples/data/sample_gene.fasta'"

**Expected**:
- Quick execution (< 30s)
- Returns optimized sequence
- Shows restriction site removal statistics

### Prompt 4: GC Content Optimization
"Run optimize_gc_content on examples/data/high_gc_sequence.fasta with gc_min=0.4 and gc_max=0.6"

**Expected**:
- Optimizes sequence within GC bounds
- Returns analysis of GC content before/after

### Prompt 5: Manufacturing Constraints
"Apply manufacturing constraints to examples/data/sample_gene.fasta for provider 'gen9' and save output to results/manufacturing_optimized.fasta"

**Expected**:
- Applies Gen9-specific constraints
- Creates output file at specified location
- Returns compliance analysis

### Prompt 6: Sequence Validation
"Validate the DNA sequence 'ATGCGTACGTAGCTAGCTAG' using validate_dna_sequence"

**Expected**:
- Validates sequence successfully
- Returns sequence statistics (length, GC content, etc.)

### Prompt 7: Get Optimization Presets
"Use get_optimization_presets to show me all available species, providers, and enzyme sets"

**Expected**:
- Lists all supported species
- Shows synthesis provider options
- Displays common enzyme sets

### Prompt 8: Error Handling - Invalid File
"Try running remove_restriction_sites with input_file='/nonexistent/fake_file.fasta'"

**Expected**:
- Returns structured error message
- Indicates "File not found"
- Doesn't crash or hang

## Submit API Tests (Long-Running Tasks)

### Prompt 9: Submit Codon Optimization
"Submit a codon optimization job for examples/data/sample_gene.fasta targeting e_coli"

**Expected Response Format**:
```json
{
  "status": "submitted",
  "job_id": "abc12345",
  "message": "Job submitted. Use get_job_status('abc12345') to check progress."
}
```

### Prompt 10: Check Job Status
"Check the status of job [USE_JOB_ID_FROM_PROMPT_9]"

**Expected Response Formats**:
```json
// While running:
{
  "job_id": "abc12345",
  "status": "running",
  "submitted_at": "2024-01-01T12:00:00",
  "started_at": "2024-01-01T12:01:00"
}

// When completed:
{
  "job_id": "abc12345",
  "status": "completed",
  "submitted_at": "2024-01-01T12:00:00",
  "started_at": "2024-01-01T12:01:00",
  "completed_at": "2024-01-01T12:02:30"
}
```

### Prompt 11: Get Job Results
"Get the results for the completed codon optimization job [USE_JOB_ID]"

**Expected**:
- Returns optimization results
- Shows codon usage analysis
- Includes optimized sequence

### Prompt 12: View Job Logs
"Show me the last 20 lines of logs for job [USE_JOB_ID]"

**Expected**:
- Returns recent log entries
- Shows job progress information
- No sensitive information exposed

### Prompt 13: List All Jobs
"List all submitted jobs and their current status"

**Expected**:
- Shows all jobs from current session
- Displays status for each
- Includes submission timestamps

### Prompt 14: Submit Comprehensive Optimization
"Submit comprehensive optimization for examples/data/sample_gene.fasta with species='e_coli' and gc_target=0.55"

**Expected**:
- Returns job ID for tracking
- Starts comprehensive optimization workflow

### Prompt 15: Cancel Running Job
"Submit a codon optimization job for examples/data/sample_gene.fasta, then immediately cancel it using cancel_job"

**Expected**:
- Job submission succeeds
- Cancellation succeeds or job completes before cancellation

## Batch Processing Tests

### Prompt 16: Batch Restriction Site Removal
"Process these files in batch using submit_batch_restriction_site_removal: ['examples/data/sample_gene.fasta', 'examples/data/high_gc_sequence.fasta']"

**Expected**:
- Returns batch job ID
- Processes multiple files
- Creates organized output

### Prompt 17: Batch GC Optimization
"Submit batch GC optimization for the same files with gc_min=0.4 and gc_max=0.6"

**Expected**:
- Handles multiple files
- Applies same GC constraints to all
- Returns batch job status

### Prompt 18: Batch Job Status
"Check the status of the batch job [USE_BATCH_JOB_ID]"

**Expected**:
- Shows progress for each file in batch
- Indicates overall batch status

## Real-World End-to-End Scenarios

### Prompt 19: Full Optimization Pipeline
"I have a protein-coding sequence in examples/data/sample_gene.fasta. First analyze its properties using validate_dna_sequence, then remove restriction sites, optimize GC content to 45-55%, and finally apply Gen9 manufacturing constraints. Show me the results of each step."

**Expected Workflow**:
1. Sequence validation with statistics
2. Restriction site removal with before/after analysis
3. GC optimization within specified range
4. Manufacturing constraint application
5. Summary comparison of original vs final sequence

### Prompt 20: Iterative Analysis with Job Management
"Submit a comprehensive optimization job for examples/data/sample_gene.fasta. While it's running, check the progress every 30 seconds using get_job_status. When it completes, show me the results and logs."

**Expected**:
- Job submission with tracking ID
- Status updates showing progression
- Final results when complete
- Relevant log entries

### Prompt 21: Comparison Task
"Optimize examples/data/sample_gene.fasta for two different scenarios: 1) E. coli expression with GC target 0.5, and 2) Mammalian expression with GC target 0.6. Compare the results and tell me which optimization was more effective."

**Expected**:
- Two separate optimization jobs
- Side-by-side comparison of results
- Analysis of effectiveness metrics

### Prompt 22: Error Recovery Scenario
"Submit a codon optimization job with an invalid species parameter 'fake_species'. When it fails, show me the error log and suggest what parameters are valid using get_optimization_presets."

**Expected**:
- Job submission (may succeed with invalid params)
- Error detection in logs
- Helpful error messages
- Valid parameter suggestions

### Prompt 23: Complex Batch Processing
"Process all FASTA files in examples/data/ directory in a single batch job for restriction site removal targeting Type IIS enzymes only (BsaI, BsmBI, BbsI, AarI)."

**Expected**:
- Batch processing of multiple files
- Specific enzyme targeting
- Organized output structure

## Parameter Validation Tests

### Prompt 24: Test Parameter Boundaries
"Test optimize_gc_content with these parameter sets:
- Valid: gc_min=0.3, gc_max=0.7
- Invalid: gc_min=0.8, gc_max=0.6 (min > max)
- Invalid: gc_min=-0.1, gc_max=1.5 (out of range)"

**Expected**:
- Valid parameters work correctly
- Invalid parameters return helpful error messages
- No crashes or undefined behavior

### Prompt 25: File Path Resolution
"Test remove_restriction_sites with these different path formats:
- Absolute path: '/home/user/examples/data/sample_gene.fasta'
- Relative path: 'examples/data/sample_gene.fasta'
- Non-existent path: 'examples/data/missing_file.fasta'"

**Expected**:
- Both valid paths work correctly
- Invalid path returns clear error message
- Path resolution is consistent

## Performance and Reliability Tests

### Prompt 26: Concurrent Job Submission
"Submit 3 different optimization jobs simultaneously:
1. Codon optimization for examples/data/sample_gene.fasta
2. GC optimization for examples/data/high_gc_sequence.fasta
3. Manufacturing constraints for examples/data/sample_gene.fasta
Then track all jobs using list_jobs."

**Expected**:
- All jobs submit successfully
- Job queue handles multiple submissions
- Status tracking works for concurrent jobs

### Prompt 27: Large Sequence Handling
"Submit comprehensive optimization for the largest sequence file available (examples/data/example_sequence.gbk if it's large, or create a test with a long sequence)."

**Expected**:
- Handles large sequences appropriately
- May take longer but completes successfully
- Progress tracking works for long-running jobs

## Summary Test Checklist

For each test prompt, verify:
- [ ] Tool executes without Python errors
- [ ] Returns structured response (JSON format for tools)
- [ ] Error messages are clear and actionable
- [ ] File paths resolve correctly
- [ ] Output files are created as expected
- [ ] Job IDs are valid and trackable
- [ ] Response times are reasonable (sync < 30s, submit < 5s to return job_id)
- [ ] No sensitive information exposed in logs/errors
- [ ] Memory usage remains stable
- [ ] All parameters work as documented

## Notes for Test Execution

1. **Test Order**: Run prompts sequentially to build on previous results (job IDs, output files)
2. **Error Documentation**: Record any issues found with prompt number and description
3. **Performance Tracking**: Note response times for sync vs async operations
4. **File Management**: Verify output files are created and accessible
5. **Job Persistence**: Check if jobs persist across server restarts

## Expected Success Criteria

- **Tool Discovery**: All 14 tools discoverable and documented
- **Sync Operations**: Complete within 30 seconds with valid results
- **Submit Operations**: Return job ID within 5 seconds, jobs complete successfully
- **Job Management**: Full lifecycle works (submit → status → result → log)
- **Batch Processing**: Handles multiple files correctly
- **Error Handling**: Clear, structured error messages
- **Parameter Validation**: Proper validation with helpful messages
- **File I/O**: Reliable file reading/writing with path resolution
- **Performance**: Stable memory usage, reasonable response times
- **Integration**: Seamless operation within Claude Code interface