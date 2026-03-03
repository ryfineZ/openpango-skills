---
name: evolution
description: "Git-sandboxed evolution protocol for self-improvement."
version: "1.0.0"
user-invocable: true
metadata:
  capabilities:
    - evolution/sandbox
    - evolution/mutate
    - evolution/test
  author: "OpenPango Contributor"
  license: "MIT"
---

# Git-Sandboxed Evolution Protocol

Self-improvement through safe, sandboxed code evolution.

## Features

- **Git Sandbox**: Isolated git repository for safe mutations
- **Mutation Engine**: Generate code mutations
- **Test Runner**: Automated testing of mutations
- **Fitness Evaluation**: Score mutations by quality

## Usage

```python
from skills.evolution.evolution_engine import EvolutionEngine

engine = EvolutionEngine("/path/to/repo")

# Create sandbox
sandbox = engine.create_sandbox()

# Generate mutations
mutations = engine.mutate(sandbox, "path/to/file.py")

# Test mutations
results = engine.test(sandbox, mutations)

# Apply best mutation
engine.apply_best(sandbox, results)
```
