#!/usr/bin/env python3
"""test_evolution_engine.py - Tests for evolution engine."""

import os
import sys
import tempfile
import unittest
import subprocess

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from skills.evolution.evolution_engine import EvolutionEngine, Mutation


class TestMutation(unittest.TestCase):
    """Test Mutation class."""
    
    def test_mutation_creation(self):
        mutation = Mutation("test_id", "test.py", "original", "mutated", "test_type")
        
        self.assertEqual(mutation.id, "test_id")
        self.assertEqual(mutation.file_path, "test.py")
        self.assertEqual(mutation.original, "original")
        self.assertEqual(mutation.mutated, "mutated")
        self.assertEqual(mutation.mutation_type, "test_type")
        self.assertIsNone(mutation.fitness_score)
    
    def test_mutation_to_dict(self):
        mutation = Mutation("test_id", "test.py", "original", "mutated", "test_type")
        mutation.fitness_score = 0.8
        
        result = mutation.to_dict()
        
        self.assertEqual(result["id"], "test_id")
        self.assertEqual(result["fitness_score"], 0.8)


class TestEvolutionEngine(unittest.TestCase):
    """Test Evolution Engine."""
    
    def setUp(self):
        """Set up test repository."""
        self.temp_dir = tempfile.mkdtemp()
        self.repo_path = os.path.join(self.temp_dir, "test_repo")
        os.makedirs(self.repo_path)
        
        # Initialize git repo
        subprocess.run(["git", "init"], cwd=self.repo_path, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=self.repo_path, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.repo_path, capture_output=True)
        
        # Create test file
        test_file = os.path.join(self.repo_path, "test.py")
        with open(test_file, "w") as f:
            f.write("x = 1\ny = 2\nz = x + y\n")
        
        subprocess.run(["git", "add", "."], cwd=self.repo_path, capture_output=True)
        subprocess.run(["git", "commit", "-m", "Initial"], cwd=self.repo_path, capture_output=True)
        
        self.engine = EvolutionEngine(self.repo_path)
    
    def tearDown(self):
        """Clean up test repository."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_create_sandbox(self):
        sandbox_id = self.engine.create_sandbox()
        
        self.assertIsNotNone(sandbox_id)
        self.assertIn(sandbox_id, self.engine.sandboxes)
        
        # Clean up
        self.engine.delete_sandbox(sandbox_id)
    
    def test_delete_sandbox(self):
        sandbox_id = self.engine.create_sandbox()
        result = self.engine.delete_sandbox(sandbox_id)
        
        self.assertTrue(result)
        self.assertNotIn(sandbox_id, self.engine.sandboxes)
    
    def test_mutate(self):
        sandbox_id = self.engine.create_sandbox()
        
        mutations = self.engine.mutate(sandbox_id, "test.py", count=3)
        
        self.assertEqual(len(mutations), 3)
        self.assertEqual(mutations[0].file_path, "test.py")
        
        self.engine.delete_sandbox(sandbox_id)
    
    def test_apply_mutation_variable_rename(self):
        code = "x = 1\ny = 2\n"
        mutated = self.engine._apply_mutation(code, "variable_rename")
        
        # Should be different (variable renamed)
        self.assertNotEqual(code, mutated)
    
    def test_apply_mutation_condition_flip(self):
        code = "if x == 1:\n    pass\n"
        mutated = self.engine._apply_mutation(code, "condition_flip")
        
        # condition_flip swaps == and != and True/False
    
    def test_apply_mutation_constant_change(self):
        code = "x = 10\n"
        mutated = self.engine._apply_mutation(code, "constant_change")
        
        # Should be different
        self.assertNotEqual(code, mutated)
    
    def test_evaluate_fitness(self):
        mutation = Mutation("test_id", "test.py", "x = 100\n", "x = 10\n", "constant_change")
        mutation.test_results = {"passed": True}
        
        scores = self.engine.evaluate_fitness([mutation])
        
        self.assertIn("test_id", scores)
        self.assertGreater(scores["test_id"], 0)


if __name__ == "__main__":
    unittest.main()
