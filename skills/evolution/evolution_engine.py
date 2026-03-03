#!/usr/bin/env python3
"""
evolution_engine.py - Git-sandboxed evolution protocol.
"""

import os
import json
import logging
import subprocess
import shutil
import random
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from pathlib import Path
import tempfile
import re

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(name)s] %(levelname)s: %(message)s')
logger = logging.getLogger("Evolution")


class EvolutionError(Exception):
    pass


class Mutation:
    """Represents a code mutation."""
    
    def __init__(self, mutation_id: str, file_path: str, original: str, mutated: str, mutation_type: str):
        self.id = mutation_id
        self.file_path = file_path
        self.original = original
        self.mutated = mutated
        self.mutation_type = mutation_type
        self.fitness_score: Optional[float] = None
        self.test_results: Optional[Dict] = None
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "file_path": self.file_path,
            "mutation_type": self.mutation_type,
            "fitness_score": self.fitness_score,
            "test_results": self.test_results,
        }


class EvolutionEngine:
    """
    Git-sandboxed evolution engine.
    
    Provides safe code evolution through sandboxed mutations.
    """
    
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.sandboxes: Dict[str, Path] = {}
        self.mutations: Dict[str, Mutation] = {}
    
    def create_sandbox(self, sandbox_id: Optional[str] = None) -> str:
        """
        Create a sandboxed copy of the repository.
        
        Args:
            sandbox_id: Optional sandbox ID
            
        Returns:
            Sandbox ID
        """
        sandbox_id = sandbox_id or self._generate_id()
        sandbox_path = Path(tempfile.mkdtemp(prefix=f"evolution_{sandbox_id}_"))
        
        # Clone repository
        subprocess.run(
            ["git", "clone", str(self.repo_path), str(sandbox_path)],
            capture_output=True,
            check=True
        )
        
        self.sandboxes[sandbox_id] = sandbox_path
        logger.info(f"Created sandbox: {sandbox_id}")
        return sandbox_id
    
    def _generate_id(self) -> str:
        return hashlib.md5(str(datetime.utcnow()).encode()).hexdigest()[:8]
    
    def delete_sandbox(self, sandbox_id: str) -> bool:
        """Delete a sandbox."""
        if sandbox_id in self.sandboxes:
            shutil.rmtree(self.sandboxes[sandbox_id])
            del self.sandboxes[sandbox_id]
            logger.info(f"Deleted sandbox: {sandbox_id}")
            return True
        return False
    
    def mutate(
        self,
        sandbox_id: str,
        file_path: str,
        mutation_type: Optional[str] = None,
        count: int = 5
    ) -> List[Mutation]:
        """
        Generate mutations for a file.
        
        Args:
            sandbox_id: Sandbox ID
            file_path: File to mutate
            mutation_type: Type of mutation (optional)
            count: Number of mutations to generate
            
        Returns:
            List of mutations
        """
        if sandbox_id not in self.sandboxes:
            raise EvolutionError(f"Sandbox not found: {sandbox_id}")
        
        sandbox_path = self.sandboxes[sandbox_id]
        target_file = sandbox_path / file_path
        
        if not target_file.exists():
            raise EvolutionError(f"File not found: {file_path}")
        
        with open(target_file) as f:
            original_code = f.read()
        
        mutations = []
        mutation_types = mutation_type or random.choice([
            "variable_rename",
            "loop_unroll",
            "condition_flip",
            "constant_change",
            "function_inline",
        ])
        
        for i in range(count):
            mutation_id = f"{sandbox_id}_{i}"
            mutated_code = self._apply_mutation(original_code, mutation_types)
            
            mutation = Mutation(
                mutation_id=mutation_id,
                file_path=file_path,
                original=original_code,
                mutated=mutated_code,
                mutation_type=mutation_types
            )
            
            self.mutations[mutation_id] = mutation
            mutations.append(mutation)
        
        logger.info(f"Generated {len(mutations)} mutations for {file_path}")
        return mutations
    
    def _apply_mutation(self, code: str, mutation_type: str) -> str:
        """Apply a mutation to code."""
        lines = code.split('\n')
        
        if mutation_type == "variable_rename":
            # Rename variables
            var_pattern = r'\b([a-z_][a-z0-9_]*)\b'
            matches = list(set(re.findall(var_pattern, code)))
            if matches:
                old_var = random.choice(matches)
                new_var = old_var + "_mutated"
                code = re.sub(rf'\b{old_var}\b', new_var, code)
        
        elif mutation_type == "condition_flip":
            # Flip conditions
            code = code.replace(" == ", " != ")
            code = code.replace(" != ", " == ")
            code = code.replace("True", "False")
            code = code.replace("False", "True")
        
        elif mutation_type == "constant_change":
            # Change constants
            num_pattern = r'\b(\d+)\b'
            matches = re.findall(num_pattern, code)
            if matches:
                old_num = random.choice(matches)
                new_num = str(int(old_num) + random.randint(-10, 10))
                code = re.sub(rf'\b{old_num}\b', new_num, code, count=1)
        
        elif mutation_type == "loop_unroll":
            # Simplify loops (placeholder)
            code = code.replace("for i in range(", "for _ in range(")
        
        return code
    
    def test(
        self,
        sandbox_id: str,
        mutations: List[Mutation],
        test_command: str = "pytest"
    ) -> Dict[str, Dict]:
        """
        Test mutations in sandbox.
        
        Args:
            sandbox_id: Sandbox ID
            mutations: Mutations to test
            test_command: Test command to run
            
        Returns:
            Test results per mutation
        """
        if sandbox_id not in self.sandboxes:
            raise EvolutionError(f"Sandbox not found: {sandbox_id}")
        
        sandbox_path = self.sandboxes[sandbox_id]
        results = {}
        
        for mutation in mutations:
            # Write mutated code
            target_file = sandbox_path / mutation.file_path
            with open(target_file, 'w') as f:
                f.write(mutation.mutated)
            
            # Run tests
            try:
                result = subprocess.run(
                    test_command.split(),
                    cwd=sandbox_path,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                mutation.test_results = {
                    "passed": result.returncode == 0,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                }
                
            except subprocess.TimeoutExpired:
                mutation.test_results = {
                    "passed": False,
                    "error": "Timeout",
                }
            except Exception as e:
                mutation.test_results = {
                    "passed": False,
                    "error": str(e),
                }
            
            # Restore original code
            with open(target_file, 'w') as f:
                f.write(mutation.original)
            
            results[mutation.id] = mutation.test_results
        
        logger.info(f"Tested {len(mutations)} mutations")
        return results
    
    def evaluate_fitness(
        self,
        mutations: List[Mutation],
        criteria: Optional[Dict] = None
    ) -> Dict[str, float]:
        """
        Evaluate fitness of mutations.
        
        Args:
            mutations: Mutations to evaluate
            criteria: Fitness criteria
            
        Returns:
            Fitness scores
        """
        criteria = criteria or {"test_passed": 0.5, "code_length": 0.3, "complexity": 0.2}
        
        scores = {}
        
        for mutation in mutations:
            score = 0.0
            
            # Test passed
            if mutation.test_results and mutation.test_results.get("passed"):
                score += criteria["test_passed"]
            
            # Code length (shorter is better)
            if len(mutation.mutated) < len(mutation.original):
                score += criteria["code_length"]
            
            # Complexity (simpler is better)
            original_complexity = mutation.original.count("if ") + mutation.original.count("for ")
            mutated_complexity = mutation.mutated.count("if ") + mutation.mutated.count("for ")
            if mutated_complexity <= original_complexity:
                score += criteria["complexity"]
            
            mutation.fitness_score = score
            scores[mutation.id] = score
        
        logger.info(f"Evaluated fitness for {len(mutations)} mutations")
        return scores
    
    def apply_best(
        self,
        sandbox_id: str,
        mutations: List[Mutation],
        min_fitness: float = 0.5
    ) -> Optional[Mutation]:
        """
        Apply the best mutation to sandbox.
        
        Args:
            sandbox_id: Sandbox ID
            mutations: Mutations to choose from
            min_fitness: Minimum fitness score
            
        Returns:
            Applied mutation or None
        """
        if sandbox_id not in self.sandboxes:
            raise EvolutionError(f"Sandbox not found: {sandbox_id}")
        
        # Filter by fitness
        valid_mutations = [m for m in mutations if m.fitness_score and m.fitness_score >= min_fitness]
        
        if not valid_mutations:
            logger.info("No valid mutations to apply")
            return None
        
        # Sort by fitness
        best_mutation = max(valid_mutations, key=lambda m: m.fitness_score)
        
        # Apply
        sandbox_path = self.sandboxes[sandbox_id]
        target_file = sandbox_path / best_mutation.file_path
        
        with open(target_file, 'w') as f:
            f.write(best_mutation.mutated)
        
        logger.info(f"Applied best mutation: {best_mutation.id} (fitness: {best_mutation.fitness_score})")
        return best_mutation
    
    def commit_sandbox(self, sandbox_id: str, message: str = "Evolution mutation") -> str:
        """Commit changes in sandbox."""
        if sandbox_id not in self.sandboxes:
            raise EvolutionError(f"Sandbox not found: {sandbox_id}")
        
        sandbox_path = self.sandboxes[sandbox_id]
        
        subprocess.run(["git", "add", "."], cwd=sandbox_path, check=True)
        subprocess.run(["git", "commit", "-m", message], cwd=sandbox_path, check=True)
        
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=sandbox_path,
            capture_output=True,
            text=True,
            check=True
        )
        
        commit_hash = result.stdout.strip()
        logger.info(f"Committed sandbox {sandbox_id}: {commit_hash}")
        return commit_hash


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python evolution_engine.py <command>")
        print("Commands: sandbox, mutate, test")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "sandbox":
        engine = EvolutionEngine(".")
        sandbox_id = engine.create_sandbox()
        print(f"Created sandbox: {sandbox_id}")
    
    elif cmd == "mutate":
        engine = EvolutionEngine(".")
        sandbox_id = sys.argv[2]
        file_path = sys.argv[3]
        mutations = engine.mutate(sandbox_id, file_path)
        print(f"Generated {len(mutations)} mutations")
