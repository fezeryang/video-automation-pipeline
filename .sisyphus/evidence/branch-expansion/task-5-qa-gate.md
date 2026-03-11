# QA Gate Command Set

This document defines the concrete, runnable commands for the Video Automation Pipeline QA gate.

## 1. Current Executable Baseline (MANDATORY)

These commands MUST pass before any PR is merged.

### 1.1 Unit & Integration Tests
```bash
# Run all tests in the tests/ directory
pytest tests/
```

### 1.2 Build Verification
```bash
# Verify full build on the demo project
python3.11 build.py --project ./projects/demo
```

### 1.3 Incremental Build Verification
```bash
# Verify incremental build on the demo project
python3.11 build_incremental.py --project ./projects/demo
```

### 1.4 Smoke/E2E Test (Optional but Recommended)
```bash
# Run full E2E test with a sample PDF
python3.11 run_e2e_test.py test_input.pdf
```

## 2. Future Gates (NOT YET CONFIGURED)

These tools are not currently configured in the repository but are recommended for future implementation.

### 2.1 Linting
- **Tool**: `flake8` or `pylint`
- **Command**: `flake8 src/ tests/`

### 2.2 Type Checking
- **Tool**: `mypy`
- **Command**: `mypy src/`

### 2.3 Code Formatting
- **Tool**: `black`
- **Command**: `black --check src/ tests/`

## 3. PR Checklist

All PRs must include the following in their description:

- **Scope Boundary**: Confirmation that the PR stays within its intended scope.
- **Verification Evidence**: Logs or command output showing successful runs of the mandatory commands.
- **Rollback Note**: A brief plan for reverting changes if they break the pipeline.

# QA Gate Definition

This document defines the mandatory QA gate commands and the PR checklist for the `videoauto` project.

## QA Gate Commands

The following commands must pass before any code is merged:

| Category | Command |
|----------|---------|
| **Lint** | `python3 -m flake8 src/ tests/ --max-line-length=120` |
| **Type Check** | `python3 -m mypy src/ --ignore-missing-imports` |
| **Test** | `python3 -m pytest tests/ -v` |
| **Build Smoke** | `python3 build.py --project ./projects/demo --dry-run` |
,
## PR Checklist

Every Pull Request must include the following checklist in its description:

- [ ] **Scope Confirmation**: I have only modified files within my assigned scope.
- [ ] **Risk Assessment**: I have evaluated the potential impact of these changes.
- [ ] **Rollback Note**: I have provided a rollback plan.
- [ ] **Test Results**: I have attached evidence of successful QA command execution.

## Automation

An executable script containing these commands is available at:
`.sisyphus/evidence/branch-expansion/task-5-qa-commands.sh`