#!/usr/bin/env python3
"""
Unit tests for RISC-V Instruction Set Explorer
"""

import unittest
import json
import os
import tempfile
import shutil
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock
from riscv_explorer import (
    InstructionSetParser,
    ISAManualCrossReference,
    InstructionGraphGenerator
)


class TestInstructionSetParser(unittest.TestCase):
    """Test cases for Tier 1: Instruction Set Parsing"""
    
    def setUp(self):
        """Create temporary test JSON file"""
        self.temp_dir = tempfile.mkdtemp()
        self.test_json = os.path.join(self.temp_dir, "test_instr.json")
        
        # Sample test data
        self.test_data = {
            "ADD": {
                "extension": ["rv_i"],
                "mask": "0xfe00707f",
                "match": "0x33"
            },
            "SUB": {
                "extension": ["rv_i"],
                "mask": "0xfe00707f"
            },
            "MUL": {
                "extension": ["rv_m"],
                "mask": "0xfe00707f"
            },
            "SH1ADD": {
                "extension": ["rv_zba"],
                "mask": "0xfe00707f"
            },
            "MULTI_EXT": {
                "extension": ["rv_i", "rv_m"],
                "mask": "0xfe00707f"
            }
        }
        
        with open(self.test_json, 'w') as f:
            json.dump(self.test_data, f)
    
    def tearDown(self):
        """Clean up temporary files"""
        shutil.rmtree(self.temp_dir)
    
    def test_load_instructions_success(self):
        """Test successful loading of instruction JSON"""
        parser = InstructionSetParser(self.test_json)
        parser.load_instructions()
        
        self.assertEqual(len(parser.instructions), 5)
        self.assertIn("ADD", parser.instructions)
        self.assertIn("MUL", parser.instructions)
    
    def test_load_instructions_file_not_found(self):
        """Test error handling for missing file"""
        parser = InstructionSetParser("nonexistent.json")
        
        with self.assertRaises(FileNotFoundError):
            parser.load_instructions()
    
    def test_load_instructions_invalid_json(self):
        """Test error handling for invalid JSON"""
        invalid_json = os.path.join(self.temp_dir, "invalid.json")
        with open(invalid_json, 'w') as f:
            f.write("{ invalid json }")
        
        parser = InstructionSetParser(invalid_json)
        
        with self.assertRaises(ValueError):
            parser.load_instructions()
    
    def test_group_by_extension(self):
        """Test grouping instructions by extension"""
        parser = InstructionSetParser(self.test_json)
        parser.load_instructions()
        parser.group_by_extension()
        
        # Check extension groups
        self.assertIn("rv_i", parser.extension_groups)
        self.assertIn("rv_m", parser.extension_groups)
        self.assertIn("rv_zba", parser.extension_groups)
        
        # Check instruction counts
        self.assertEqual(len(parser.extension_groups["rv_i"]), 3)  # ADD, SUB, MULTI_EXT
        self.assertEqual(len(parser.extension_groups["rv_m"]), 2)  # MUL, MULTI_EXT
        self.assertEqual(len(parser.extension_groups["rv_zba"]), 1)  # SH1ADD
    
    def test_multi_extension_detection(self):
        """Test detection of multi-extension instructions"""
        parser = InstructionSetParser(self.test_json)
        parser.load_instructions()
        parser.group_by_extension()
        
        # Check multi-extension instructions
        self.assertEqual(len(parser.multi_extension_instrs), 1)
        mnemonic, extensions = parser.multi_extension_instrs[0]
        self.assertEqual(mnemonic, "MULTI_EXT")
        self.assertIn("rv_i", extensions)
        self.assertIn("rv_m", extensions)
    
    def test_get_extensions(self):
        """Test getting set of all extensions"""
        parser = InstructionSetParser(self.test_json)
        parser.load_instructions()
        parser.group_by_extension()
        
        extensions = parser.get_extensions()
        
        self.assertEqual(len(extensions), 3)
        self.assertIn("rv_i", extensions)
        self.assertIn("rv_m", extensions)
        self.assertIn("rv_zba", extensions)
    
    def test_handle_string_extension_format(self):
        """Test handling of extension as string instead of list"""
        test_data = {
            "INSTR1": {
                "extension": "rv_i"  # String instead of list
            }
        }
        
        json_path = os.path.join(self.temp_dir, "string_ext.json")
        with open(json_path, 'w') as f:
            json.dump(test_data, f)
        
        parser = InstructionSetParser(json_path)
        parser.load_instructions()
        parser.group_by_extension()
        
        self.assertIn("rv_i", parser.extension_groups)
        self.assertEqual(len(parser.extension_groups["rv_i"]), 1)


class TestISAManualCrossReference(unittest.TestCase):
    """Test cases for Tier 2: ISA Manual Cross-Reference"""
    
    def setUp(self):
        """Create temporary manual directory structure"""
        self.temp_dir = tempfile.mkdtemp()
        self.manual_path = os.path.join(self.temp_dir, "manual")
        self.src_dir = os.path.join(self.manual_path, "src")
        os.makedirs(self.src_dir)
        
        # Create sample AsciiDoc files
        with open(os.path.join(self.src_dir, "test1.adoc"), 'w') as f:
            f.write("""
            = RISC-V Extensions
            
            This document describes the Zba extension and the M extension.
            The RV32I base instruction set is also covered.
            Some instructions use the Zicsr extension.
            """)
        
        with open(os.path.join(self.src_dir, "test2.adoc"), 'w') as f:
            f.write("""
            = Advanced Extensions
            
            The Zbb extension provides bit manipulation.
            Floating point is handled by the F extension.
            """)
    
    def tearDown(self):
        """Clean up temporary files"""
        shutil.rmtree(self.temp_dir)
    
    def test_scan_manual_sources(self):
        """Test scanning AsciiDoc files for extensions"""
        cross_ref = ISAManualCrossReference(self.manual_path)
        cross_ref.scan_manual_sources()
        
        # Should find various extensions
        self.assertGreater(len(cross_ref.manual_extensions), 0)
        
        # Normalize and check for key extensions
        normalized = {cross_ref.normalize_extension_name(e) 
                     for e in cross_ref.manual_extensions}
        
        self.assertIn("zba", normalized)
        self.assertIn("m", normalized)
        self.assertIn("zicsr", normalized)
    
    def test_normalize_extension_name(self):
        """Test extension name normalization"""
        cross_ref = ISAManualCrossReference(self.manual_path)
        
        # Test various formats
        self.assertEqual(cross_ref.normalize_extension_name("rv_zba"), "zba")
        self.assertEqual(cross_ref.normalize_extension_name("Zba"), "zba")
        self.assertEqual(cross_ref.normalize_extension_name("RV_ZBA"), "zba")
        self.assertEqual(cross_ref.normalize_extension_name("rv32i"), "32i")
    
    def test_cross_reference(self):
        """Test cross-referencing JSON and manual extensions"""
        cross_ref = ISAManualCrossReference(self.manual_path)
        cross_ref.scan_manual_sources()
        
        # Sample JSON extensions
        json_extensions = {"rv_zba", "rv_m", "rv_custom", "rv_i"}
        
        matched, json_only, manual_only = cross_ref.cross_reference(json_extensions)
        
        # Should find some matches
        self.assertGreater(len(matched), 0)
        
        # rv_custom should be in JSON only
        self.assertIn("rv_custom", json_only)
    
    @patch('subprocess.run')
    def test_clone_manual_success(self, mock_run):
        """Test successful cloning of manual repository"""
        temp_manual = os.path.join(self.temp_dir, "new_manual")
        cross_ref = ISAManualCrossReference(temp_manual)
        
        mock_run.return_value = MagicMock(returncode=0)
        
        cross_ref.clone_manual()
        
        # Should have called git clone
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "git")
        self.assertEqual(args[1], "clone")


class TestInstructionGraphGenerator(unittest.TestCase):
    """Test cases for Tier 3: Graph Generation"""
    
    def setUp(self):
        """Create sample extension groups"""
        self.extension_groups = {
            "rv_i": ["ADD", "SUB", "AND", "OR"],
            "rv_m": ["MUL", "DIV", "ADD"],  # Shares ADD with rv_i
            "rv_zba": ["SH1ADD", "SH2ADD"],
            "rv_zbb": ["CLZ", "CTZ", "SH1ADD"]  # Shares SH1ADD with rv_zba
        }
    
    def test_find_shared_instructions(self):
        """Test finding shared instructions between extensions"""
        graph_gen = InstructionGraphGenerator(self.extension_groups)
        graph_gen.find_shared_instructions()
        
        # Should find shared edges
        self.assertGreater(len(graph_gen.shared_edges), 0)
        
        # Check specific shared instruction
        found_i_m_share = False
        found_zba_zbb_share = False
        
        for ext1, ext2, count in graph_gen.shared_edges:
            if {ext1, ext2} == {"rv_i", "rv_m"}:
                found_i_m_share = True
                self.assertEqual(count, 1)  # Only ADD is shared
            if {ext1, ext2} == {"rv_zba", "rv_zbb"}:
                found_zba_zbb_share = True
                self.assertEqual(count, 1)  # Only SH1ADD is shared
        
        self.assertTrue(found_i_m_share)
        self.assertTrue(found_zba_zbb_share)
    
    def test_generate_text_graph(self):
        """Test text graph generation"""
        graph_gen = InstructionGraphGenerator(self.extension_groups)
        graph_gen.find_shared_instructions()
        
        text_graph = graph_gen.generate_text_graph()
        
        # Should contain key elements
        self.assertIn("TIER 3", text_graph)
        self.assertIn("shared", text_graph)
        self.assertIn("Total connections", text_graph)
    
    def test_empty_extension_groups(self):
        """Test handling of empty extension groups"""
        graph_gen = InstructionGraphGenerator({})
        graph_gen.find_shared_instructions()
        
        self.assertEqual(len(graph_gen.shared_edges), 0)
        
        text_graph = graph_gen.generate_text_graph()
        self.assertIn("No shared instructions", text_graph)
    
    def test_no_shared_instructions(self):
        """Test case where no instructions are shared"""
        extension_groups = {
            "rv_i": ["ADD", "SUB"],
            "rv_m": ["MUL", "DIV"],
            "rv_f": ["FADD", "FSUB"]
        }
        
        graph_gen = InstructionGraphGenerator(extension_groups)
        graph_gen.find_shared_instructions()
        
        self.assertEqual(len(graph_gen.shared_edges), 0)


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and error handling"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_empty_instruction_dict(self):
        """Test handling of empty instruction dictionary"""
        json_path = os.path.join(self.temp_dir, "empty.json")
        with open(json_path, 'w') as f:
            json.dump({}, f)
        
        parser = InstructionSetParser(json_path)
        parser.load_instructions()
        parser.group_by_extension()
        
        self.assertEqual(len(parser.instructions), 0)
        self.assertEqual(len(parser.extension_groups), 0)
        self.assertEqual(len(parser.multi_extension_instrs), 0)
    
    def test_instruction_without_extension_field(self):
        """Test handling of instruction without extension field"""
        test_data = {
            "INSTR1": {
                "mask": "0xfe00707f"
                # No extension field
            }
        }
        
        json_path = os.path.join(self.temp_dir, "no_ext.json")
        with open(json_path, 'w') as f:
            json.dump(test_data, f)
        
        parser = InstructionSetParser(json_path)
        parser.load_instructions()
        parser.group_by_extension()
        
        # Should handle gracefully
        self.assertEqual(len(parser.extension_groups), 0)
    
    def test_special_characters_in_extension_names(self):
        """Test handling of special characters in extension names"""
        cross_ref = ISAManualCrossReference(self.temp_dir)
        
        # Test various edge cases
        self.assertEqual(cross_ref.normalize_extension_name("rv_zba_1.0"), "zba_1.0")
        self.assertEqual(cross_ref.normalize_extension_name("RV-ZBA"), "zba")
        self.assertEqual(cross_ref.normalize_extension_name("__rv__zba__"), "zba")


def run_tests():
    """Run all tests and generate report"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test cases
    suite.addTests(loader.loadTestsFromTestCase(TestInstructionSetParser))
    suite.addTests(loader.loadTestsFromTestCase(TestISAManualCrossReference))
    suite.addTests(loader.loadTestsFromTestCase(TestInstructionGraphGenerator))
    suite.addTests(loader.loadTestsFromTestCase(TestEdgeCases))
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("="*70)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
