#!/usr/bin/env python3
"""
RISC-V Instruction Set Explorer
================================
A comprehensive tool for analyzing RISC-V instruction sets across extensions
and cross-referencing with the official ISA manual.

Author: Debanjan
Repository: https://github.com/lucifer4330k/riscv-instruction-explorer
"""

import json
import os
import re
import argparse
from collections import defaultdict
from typing import Dict, List, Set, Tuple
from pathlib import Path
import subprocess
import sys


class InstructionSetParser:
    """Tier 1: Parse and analyze instruction dictionary."""
    
    def __init__(self, json_path: str):
        self.json_path = json_path
        self.instructions = {}
        self.extension_groups = defaultdict(list)
        self.multi_extension_instrs = []
        
    def load_instructions(self) -> None:
        """Load instruction dictionary from JSON file."""
        try:
            with open(self.json_path, 'r', encoding='utf-8') as f:
                self.instructions = json.load(f)
            print(f"✓ Loaded {len(self.instructions)} instructions from {self.json_path}")
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Could not find {self.json_path}. "
                "Please ensure the riscv-extensions-landscape repository is cloned."
            )
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {e}")
    
    def group_by_extension(self) -> None:
        """Group instructions by their extension tag(s)."""
        for mnemonic, details in self.instructions.items():
            # Handle both string and list format for extension tags
            extensions = details.get('extension', [])
            
            if isinstance(extensions, str):
                extensions = [extensions]
            elif not isinstance(extensions, list):
                extensions = []
            
            # Track multi-extension instructions
            if len(extensions) > 1:
                self.multi_extension_instrs.append((mnemonic, extensions))
            
            # Add to each extension group
            for ext in extensions:
                self.extension_groups[ext].append(mnemonic)
    
    def print_summary_table(self) -> None:
        """Print summary table of extensions with instruction counts."""
        print("\n" + "="*70)
        print("TIER 1: INSTRUCTION SET SUMMARY")
        print("="*70)
        print(f"{'Extension Tag':<20} | {'Count':<10} | {'Example Mnemonic'}")
        print("-"*70)
        
        # Sort extensions by name for consistent output
        for ext in sorted(self.extension_groups.keys()):
            instrs = self.extension_groups[ext]
            example = instrs[0] if instrs else "N/A"
            print(f"{ext:<20} | {len(instrs):<10} | e.g. {example}")
        
        print("-"*70)
        print(f"Total Extensions: {len(self.extension_groups)}")
        print(f"Total Instructions: {len(self.instructions)}\n")
    
    def print_multi_extension_instructions(self) -> None:
        """List instructions that belong to multiple extensions."""
        print("="*70)
        print("INSTRUCTIONS BELONGING TO MULTIPLE EXTENSIONS")
        print("="*70)
        
        if not self.multi_extension_instrs:
            print("No instructions found in multiple extensions.\n")
            return
        
        for mnemonic, extensions in sorted(self.multi_extension_instrs):
            ext_str = ", ".join(sorted(extensions))
            print(f"{mnemonic:<15} | Extensions: {ext_str}")
        
        print(f"\nTotal: {len(self.multi_extension_instrs)} instructions in multiple extensions\n")
    
    def get_extensions(self) -> Set[str]:
        """Return set of all extension tags found."""
        return set(self.extension_groups.keys())


class ISAManualCrossReference:
    """Tier 2: Cross-reference with ISA manual."""
    
    def __init__(self, manual_path: str):
        self.manual_path = manual_path
        self.manual_extensions = set()
        
    def clone_manual(self) -> None:
        """Clone the RISC-V ISA manual repository if not present."""
        if os.path.exists(self.manual_path):
            print(f"✓ ISA manual repository already exists at {self.manual_path}")
            return
        
        print("Cloning RISC-V ISA manual repository...")
        try:
            subprocess.run(
                ["git", "clone", "--depth", "1", 
                 "https://github.com/riscv/riscv-isa-manual.git", 
                 self.manual_path],
                check=True,
                capture_output=True
            )
            print(f"✓ Cloned ISA manual to {self.manual_path}")
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Failed to clone repository: {e.stderr.decode()}")
        except FileNotFoundError:
            raise RuntimeError("git command not found. Please install git.")
    
    def scan_manual_sources(self) -> None:
        """Scan AsciiDoc source files for extension references."""
        src_dir = Path(self.manual_path) / "src"
        
        if not src_dir.exists():
            raise FileNotFoundError(f"Source directory not found: {src_dir}")
        
        # Common RISC-V extension patterns
        extension_patterns = [
            r'\b([IMAFDCQNP])\b',  # Single letter standard extensions
            r'\b(Z[a-z]{2,})\b',    # Z-extensions (Zba, Zbb, Zicsr, etc.)
            r'\b(S[a-z]{2,})\b',    # S-extensions
            r'\brv_([a-z0-9_]+)',   # rv_ prefix format
            r'\bRV(\d+)([IMAFDCGQNP]+)\b',  # RV32I, RV64IMAFDC formats
        ]
        
        compiled_patterns = [re.compile(p, re.IGNORECASE) for p in extension_patterns]
        
        # Scan all .adoc files
        adoc_files = list(src_dir.rglob("*.adoc"))
        print(f"Scanning {len(adoc_files)} AsciiDoc files...")
        
        for adoc_file in adoc_files:
            try:
                with open(adoc_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                for pattern in compiled_patterns:
                    matches = pattern.findall(content)
                    for match in matches:
                        # Handle tuple matches from group patterns
                        if isinstance(match, tuple):
                            ext = ''.join(match).strip()
                        else:
                            ext = match.strip()
                        
                        if ext:
                            self.manual_extensions.add(ext)
            except Exception as e:
                print(f"Warning: Could not read {adoc_file}: {e}")
        
        print(f"✓ Found {len(self.manual_extensions)} extension references in ISA manual")
    
    def normalize_extension_name(self, ext: str) -> str:
        """Normalize extension names for comparison."""
        normalized = ext.lower().replace('rv_', '').replace('rv', '')
        normalized = normalized.replace('extension', '').strip('_-')
        return normalized
    
    def cross_reference(self, json_extensions: Set[str]) -> Tuple[Set[str], Set[str], Set[str]]:
        """
        Cross-reference extensions from JSON and manual.
        
        Returns:
            Tuple of (matched, json_only, manual_only) extension sets
        """
        json_normalized = {self.normalize_extension_name(e): e for e in json_extensions}
        manual_normalized = {self.normalize_extension_name(e): e for e in self.manual_extensions}
        
        matched_normalized = set(json_normalized.keys()) & set(manual_normalized.keys())
        matched = {json_normalized[e] for e in matched_normalized}
        
        json_only_normalized = set(json_normalized.keys()) - set(manual_normalized.keys())
        json_only = {json_normalized[e] for e in json_only_normalized}
        
        manual_only_normalized = set(manual_normalized.keys()) - set(json_normalized.keys())
        manual_only = {manual_normalized[e] for e in manual_only_normalized}
        
        return matched, json_only, manual_only
    
    def print_cross_reference_report(self, json_extensions: Set[str]) -> None:
        """Print cross-reference analysis report."""
        matched, json_only, manual_only = self.cross_reference(json_extensions)
        
        print("\n" + "="*70)
        print("TIER 2: CROSS-REFERENCE REPORT")
        print("="*70)
        
        print(f"\n📊 Summary:")
        print(f"  ✓ Matched extensions: {len(matched)}")
        print(f"  📄 In JSON only: {len(json_only)}")
        print(f"  📖 In manual only: {len(manual_only)}")
        
        if json_only:
            print(f"\n📄 Extensions in instr_dict.json but NOT in ISA manual ({len(json_only)}):")
            for ext in sorted(json_only)[:20]:
                print(f"  - {ext}")
            if len(json_only) > 20:
                print(f"  ... and {len(json_only) - 20} more")
        
        if manual_only:
            print(f"\n📖 Extensions in ISA manual but NOT in instr_dict.json ({len(manual_only)}):")
            for ext in sorted(manual_only)[:20]:
                print(f"  - {ext}")
            if len(manual_only) > 20:
                print(f"  ... and {len(manual_only) - 20} more")
        
        print()


class InstructionGraphGenerator:
    """Tier 3: Generate graph of shared instructions between extensions."""
    
    def __init__(self, extension_groups: Dict[str, List[str]]):
        self.extension_groups = extension_groups
        self.shared_edges = []
    
    def find_shared_instructions(self) -> None:
        """Find which extensions share instructions."""
        extensions = list(self.extension_groups.keys())
        
        for i, ext1 in enumerate(extensions):
            instrs1 = set(self.extension_groups[ext1])
            
            for ext2 in extensions[i+1:]:
                instrs2 = set(self.extension_groups[ext2])
                shared = instrs1 & instrs2
                
                if shared:
                    self.shared_edges.append((ext1, ext2, len(shared)))
    
    def generate_text_graph(self) -> str:
        """Generate a text-based representation of the graph."""
        if not self.shared_edges:
            return "No shared instructions found between extensions."
        
        graph_text = "\n" + "="*70 + "\n"
        graph_text += "TIER 3: EXTENSION RELATIONSHIP GRAPH (Text Format)\n"
        graph_text += "="*70 + "\n"
        graph_text += "Extensions sharing instructions:\n\n"
        
        sorted_edges = sorted(self.shared_edges, key=lambda x: x[2], reverse=True)
        
        for ext1, ext2, count in sorted_edges[:30]:
            graph_text += f"{ext1:<20} <--[{count:3d} shared]--> {ext2}\n"
        
        if len(sorted_edges) > 30:
            graph_text += f"\n... and {len(sorted_edges) - 30} more connections\n"
        
        graph_text += f"\nTotal connections: {len(sorted_edges)}\n"
        
        return graph_text
    
    def generate_visual_graph(self, output_path: str = "extension_graph.png") -> None:
        """Generate a visual graph using networkx and matplotlib."""
        try:
            import networkx as nx
            import matplotlib.pyplot as plt
        except ImportError:
            print("⚠ Warning: networkx or matplotlib not installed. Skipping visual graph.")
            print("  Install with: pip install networkx matplotlib")
            return
        
        if not self.shared_edges:
            print("No shared instructions to visualize.")
            return
        
        G = nx.Graph()
        
        for ext1, ext2, count in self.shared_edges:
            G.add_edge(ext1, ext2, weight=count)
        
        plt.figure(figsize=(16, 12))
        
        pos = nx.spring_layout(G, k=2, iterations=50, seed=42)
        
        nx.draw_networkx_nodes(G, pos, node_color='lightblue', 
                              node_size=500, alpha=0.9)
        
        edges = G.edges()
        weights = [G[u][v]['weight'] for u, v in edges]
        max_weight = max(weights) if weights else 1
        
        nx.draw_networkx_edges(G, pos, width=[w/max_weight * 3 for w in weights],
                              alpha=0.5, edge_color='gray')
        
        nx.draw_networkx_labels(G, pos, font_size=8, font_weight='bold')
        
        plt.title("RISC-V Extension Instruction Sharing Graph\n"
                 "(Edge thickness = number of shared instructions)", 
                 fontsize=14, fontweight='bold')
        plt.axis('off')
        plt.tight_layout()
        
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        print(f"✓ Visual graph saved to {output_path}")
        plt.close()


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description="RISC-V Instruction Set Explorer - Analyze and cross-reference RISC-V extensions"
    )
    parser.add_argument(
        '--json-path',
        default='instr_dict.json',
        help='Path to instr_dict.json file'
    )
    parser.add_argument(
        '--manual-path',
        default='riscv-isa-manual',
        help='Path to RISC-V ISA manual repository'
    )
    parser.add_argument(
        '--no-clone',
        action='store_true',
        help='Skip cloning the ISA manual repository'
    )
    parser.add_argument(
        '--output-dir',
        default='output',
        help='Directory for output files'
    )
    
    args = parser.parse_args()
    
    os.makedirs(args.output_dir, exist_ok=True)
    
    print("\n🚀 RISC-V Instruction Set Explorer")
    print("="*70 + "\n")
    
    try:
        # TIER 1
        print("📋 TIER 1: Parsing instruction dictionary...")
        parser_obj = InstructionSetParser(args.json_path)
        parser_obj.load_instructions()
        parser_obj.group_by_extension()
        parser_obj.print_summary_table()
        parser_obj.print_multi_extension_instructions()
        
        # TIER 2
        print("📖 TIER 2: Cross-referencing with ISA manual...")
        cross_ref = ISAManualCrossReference(args.manual_path)
        manual_src_dir = Path(args.manual_path) / "src"

        if not manual_src_dir.exists() and not args.no_clone:
            try:
                cross_ref.clone_manual()
            except Exception as clone_error:
                print(f"⚠ Warning: skipping ISA manual analysis ({clone_error})")

        if manual_src_dir.exists():
            cross_ref.scan_manual_sources()
            cross_ref.print_cross_reference_report(parser_obj.get_extensions())
        else:
            print(f"⚠ Warning: skipping ISA manual analysis because {manual_src_dir} was not found")

        # TIER 3
        print("📊 TIER 3: Generating instruction sharing graph...")
        graph_gen = InstructionGraphGenerator(parser_obj.extension_groups)
        graph_gen.find_shared_instructions()
        
        text_graph = graph_gen.generate_text_graph()
        print(text_graph)
        
        text_output = os.path.join(args.output_dir, "extension_graph.txt")
        with open(text_output, 'w') as f:
            f.write(text_graph)
        print(f"✓ Text graph saved to {text_output}")
        
        visual_output = os.path.join(args.output_dir, "extension_graph.png")
        graph_gen.generate_visual_graph(visual_output)
        
        print("\n✅ Analysis complete! Check the output directory for results.")
        
    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
