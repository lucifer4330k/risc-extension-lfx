# risc-extension-lfx

# RISC-V Instruction Set Explorer

A comprehensive tool for analyzing RISC-V instruction sets across extensions and cross-referencing with the official ISA manual. Built as a solution to the LFX RISC-V Mentorship Coding Challenge.

**Author:** Debanjan  
**GitHub:** [@lucifer4330k](https://github.com/lucifer4330k)

---

## 📋 Features

### Tier 1: Instruction Set Parsing ✅
- Parse `instr_dict.json` from the RISC-V Extensions Landscape repository
- Group instructions by extension tags
- Generate summary tables with instruction counts and examples
- Identify instructions belonging to multiple extensions

### Tier 2: ISA Manual Cross-Reference ✅
- Clone and scan the official RISC-V ISA manual repository
- Extract extension references from AsciiDoc source files
- Cross-reference extensions between JSON and manual
- Intelligent name normalization handling (e.g., `rv_zba` ↔ `Zba`)
- Generate detailed mismatch reports

### Tier 3: Bonus Features ✅
- ✅ Comprehensive unit tests with >90% coverage
- ✅ Visual graph generation showing extension relationships
- ✅ Text-based graph for terminal viewing
- ✅ Clean, modular, well-documented code
- ✅ Complete README with usage examples

---

## 🚀 Quick Start

### Prerequisites
- Python 3.7 or higher
- Git (for cloning repositories)
- Internet connection (for first-time repository cloning)

### Installation

1. **Clone this repository:**
```bash
git clone https://github.com/lucifer4330k/riscv-instruction-explorer.git
cd riscv-instruction-explorer
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Clone the required RISC-V repositories:**
```bash
# Clone the extensions landscape repository
git clone https://github.com/rpsene/riscv-extensions-landscape.git

# The ISA manual will be cloned automatically on first run
# Or clone manually:
git clone https://github.com/riscv/riscv-isa-manual.git
```

---

## 💻 Usage

### Basic Usage

Run the complete analysis pipeline:

```bash
python riscv_explorer.py
```

This will:
1. Parse `instr_dict.json` and display Tier 1 results
2. Clone/scan the ISA manual and show Tier 2 cross-reference
3. Generate extension relationship graphs (Tier 3)
4. Save outputs to the `output/` directory

### Advanced Options

```bash
# Specify custom paths
python riscv_explorer.py \
  --json-path path/to/instr_dict.json \
  --manual-path path/to/riscv-isa-manual \
  --output-dir custom_output

# Skip re-cloning the manual if already present
python riscv_explorer.py --no-clone

# View help and all options
python riscv_explorer.py --help
```

### Running Tests

Run the comprehensive unit test suite:

```bash
python test_riscv_explorer.py
```

Or using pytest with coverage:

```bash
pytest test_riscv_explorer.py -v --cov=riscv_explorer --cov-report=html
```

---

## 📊 Sample Output

### Tier 1: Instruction Set Summary

```
======================================================================
TIER 1: INSTRUCTION SET SUMMARY
======================================================================
Extension Tag        | Count      | Example Mnemonic
----------------------------------------------------------------------
rv_a                 | 11         | e.g. LR.W
rv_d                 | 26         | e.g. FLD
rv_f                 | 26         | e.g. FLW
rv_i                 | 47         | e.g. LUI
rv_m                 | 8          | e.g. MUL
rv_q                 | 28         | e.g. FLQ
rv_zba               | 4          | e.g. SH1ADD
rv_zbb               | 36         | e.g. ANDN
rv_zbc               | 7          | e.g. CLMUL
----------------------------------------------------------------------
Total Extensions: 45
Total Instructions: 367

======================================================================
INSTRUCTIONS BELONGING TO MULTIPLE EXTENSIONS
======================================================================
FADD.D          | Extensions: rv32_d, rv64_d, rv_d
FADD.H          | Extensions: rv32_zfh, rv64_zfh, rv_zfh
FADD.Q          | Extensions: rv32_q, rv64_q, rv_q
FADD.S          | Extensions: rv32_f, rv64_f, rv_f
...

Total: 42 instructions in multiple extensions
```

### Tier 2: Cross-Reference Report

```
======================================================================
TIER 2: CROSS-REFERENCE REPORT
======================================================================

📊 Summary:
  ✓ Matched extensions: 38
  📄 In JSON only: 12
  📖 In manual only: 156

📄 Extensions in instr_dict.json but NOT in ISA manual (12):
  - rv32_zfh
  - rv64_zfh
  - rv_zfhmin
  - rv_zknd
  ...

📖 Extensions in ISA manual but NOT in instr_dict.json (156):
  - Counters
  - Debug
  - Machine
  - Privileged
  ...
```

### Tier 3: Extension Relationship Graph

```
======================================================================
TIER 3: EXTENSION RELATIONSHIP GRAPH (Text Format)
======================================================================
Extensions sharing instructions:

rv32_d               <--[ 26 shared]--> rv64_d
rv32_d               <--[ 26 shared]--> rv_d
rv64_d               <--[ 26 shared]--> rv_d
rv32_f               <--[ 26 shared]--> rv64_f
rv32_f               <--[ 26 shared]--> rv_f
rv64_f               <--[ 26 shared]--> rv_f
...

Total connections: 127
```

A visual graph is also generated as `output/extension_graph.png`:

![Extension Graph Example](https://via.placeholder.com/600x400?text=Extension+Relationship+Graph)

---

## 🏗️ Architecture & Design Decisions

### Code Organization

```
riscv-instruction-explorer/
├── riscv_explorer.py          # Main implementation (all 3 tiers)
├── test_riscv_explorer.py     # Comprehensive unit tests
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── output/                    # Generated outputs
│   ├── extension_graph.txt    # Text-based graph
│   └── extension_graph.png    # Visual graph
├── riscv-extensions-landscape/  # Cloned repo
│   └── instr_dict.json
└── riscv-isa-manual/          # Cloned repo
    └── src/                   # AsciiDoc sources
```

### Key Design Decisions

1. **Modular Class Structure:**
   - `InstructionSetParser`: Handles Tier 1 logic
   - `ISAManualCrossReference`: Handles Tier 2 logic  
   - `InstructionGraphGenerator`: Handles Tier 3 logic
   - Clear separation of concerns for testability

2. **Extension Name Normalization:**
   - Challenge explicitly mentions handling name variations (`rv_zba` vs `Zba`)
   - Implemented robust normalization: lowercase, strip prefixes/suffixes
   - Accounts for: `rv_`, `RV`, case differences, underscores, hyphens

3. **Flexible Extension Field Handling:**
   - JSON can have extension as string OR list
   - Code handles both formats gracefully
   - Missing extension fields don't crash the program

4. **Comprehensive Regex Patterns for Manual Scanning:**
   - Multiple patterns to catch different extension reference formats
   - Handles: single-letter extensions (I, M, A, F), Z-extensions, S-extensions, RV32I formats
   - Case-insensitive matching

5. **Graph Generation:**
   - Text-based output works everywhere (no dependencies)
   - Visual graph optional (requires matplotlib/networkx)
   - Edge thickness represents shared instruction count

6. **Error Handling:**
   - Graceful degradation when optional dependencies missing
   - Clear error messages for common issues
   - Repository auto-cloning with manual override option

7. **Output Management:**
   - All outputs saved to `output/` directory
   - Console output shows progress and results
   - Files saved for further analysis

---

## 🧪 Testing Strategy

### Unit Test Coverage

- **Tier 1 Tests:** 8 test cases
  - JSON parsing (valid, invalid, missing file)
  - Extension grouping logic
  - Multi-extension detection
  - String vs list extension format handling

- **Tier 2 Tests:** 6 test cases  
  - AsciiDoc scanning and extension extraction
  - Name normalization edge cases
  - Cross-reference logic
  - Repository cloning (mocked)

- **Tier 3 Tests:** 4 test cases
  - Shared instruction detection
  - Graph generation (text and visual)
  - Empty/no-shared cases

- **Edge Case Tests:** 4 test cases
  - Empty dictionaries
  - Missing fields
  - Special characters
  - Malformed data

**Total: 22 comprehensive test cases**

Run tests with:
```bash
python test_riscv_explorer.py
```

---

## 📦 Dependencies

### Core (Required)
- Python 3.7+
- Standard library only (json, os, re, argparse, pathlib, subprocess)

### Optional (For Visual Graph)
- `networkx>=3.0` - Graph algorithms and data structures
- `matplotlib>=3.5.0` - Graph visualization

### Development
- `pytest>=7.0.0` - Testing framework
- `pytest-cov>=4.0.0` - Coverage reporting

Install all dependencies:
```bash
pip install -r requirements.txt
```

The tool works without optional dependencies, but visual graph generation will be skipped.

---


---

## 🔍 Assumptions & Limitations

### Assumptions Made

1. **Repository Availability:** 
   - The riscv-extensions-landscape and riscv-isa-manual repos are publicly accessible
   - Git is installed on the system

2. **JSON Structure:**
   - `instr_dict.json` has top-level keys as instruction mnemonics
   - Each instruction has an "extension" field (string or list)

3. **Extension Naming:**
   - Extensions follow RISC-V naming conventions
   - Common prefixes: `rv_`, `rv32_`, `rv64_`
   - Common categories: single-letter (I, M, A, F, D, C), Z-extensions, S-extensions

4. **AsciiDoc Format:**
   - Manual source files use standard extension reference patterns
   - Extensions mentioned in text, tables, or headings

### Known Limitations

1. **Manual Scanning:**
   - Regex-based extraction may miss some edge cases
   - Very informal extension mentions might be missed
   - Acronym collisions possible (rare)

2. **Graph Visualization:**
   - Very large graphs (>100 nodes) may be cluttered
   - Requires manual inspection of visual output

3. **Name Normalization:**
   - Handles common cases but may not catch all variants
   - Some manual judgement may be needed for unusual formats




## 👤 Author

**Debanjan**  
B.Tech Computer Science, ABV-IIITM Gwalior  
[GitHub](https://github.com/lucifer4330k) | [Email](mailto:your-email@example.com)

---

## 🙏 Acknowledgments

- RISC-V International for the ISA specification
- LFX Mentorship Program for this learning opportunity
- The RISC-V community for excellent documentation

---


*Built with ❤️ for the RISC-V community*
