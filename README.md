# Recon-Lite

<div align="center">

**⚡ A beginner-friendly CLI tool combining port scanning with HTTP request inspection ⚡**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

</div>

---

## What is Recon-Lite?

Recon-Lite is a compact but practical cybersecurity learning tool that combines two fundamental recon techniques — **port scanning** and **HTTP inspection** — into a single, streamlined CLI workflow.

Instead of learning port scanning and HTTP requests as separate exercises, Recon-Lite lets you see them work together, just like real-world reconnaissance works.

### ✨ Features

- 🔍 **Port Scanning** — Scan common TCP ports with threaded parallelism
- 🌐 **HTTP Inspection** — Send GET and POST requests to discovered web services
- 🛡️ **Security Header Analysis** — Educational observations about security-relevant headers
- 📊 **Rich CLI Output** — Color-coded tables, panels, and progress spinners
- 📁 **JSON Export** — Save structured results for later review
- 📚 **Deep Documentation** — Learn networking and HTTP concepts from first principles

---

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/swaya/recon-lite.git
cd recon-lite

# Create a virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# Install in development mode
pip install -e ".[dev]"
```

### Basic Usage

```bash
# Scan a target with default ports (21, 22, 80, 443)
python -m recon_lite example.com

# Include extended ports (8080, 8000, 3000, 8443)
python -m recon_lite example.com --extended

# Custom ports + JSON export
python -m recon_lite example.com --ports 80,443,8080 --output report.json

# Verbose mode
python -m recon_lite example.com -e -v -o scan.json
```

---

## CLI Reference

| Flag | Short | Description |
|---|---|---|
| `target` | — | Domain name or IP address (required) |
| `--ports` | `-p` | Comma-separated list of ports to scan |
| `--extended` | `-e` | Include extended ports (8080, 8000, 3000, 8443) |
| `--output` | `-o` | Save results to a JSON file |
| `--verbose` | `-v` | Show additional details during scan |
| `--version` | `-V` | Show version and exit |

---

## Project Structure

```
recon-lite/
├── recon_lite/
│   ├── __init__.py          # Package metadata
│   ├── __main__.py          # CLI entry point — orchestrates the pipeline
│   ├── constants.py         # All tunable config values in one place
│   ├── models.py            # Typed dataclasses for scan results
│   ├── validator.py         # Target validation + DNS resolution
│   ├── scanner.py           # Threaded TCP port scanning
│   ├── http_inspector.py    # HTTP GET/POST request inspection
│   ├── header_analyzer.py   # Security header observations
│   └── reporter.py          # Rich CLI output + JSON export
├── tests/                   # pytest test suite
├── docs/                    # Deep educational documentation
│   ├── CONCEPTS.md          # Networking & HTTP from the ground up
│   ├── ARCHITECTURE.md      # Why the code is structured this way
│   ├── DECISIONS.md         # Every design decision with rationale
│   ├── EXTENDING.md         # How to modify and grow the tool
│   └── WALKTHROUGH.md       # Guided line-by-line code tour
├── PRD.md                   # Product Requirements Document
├── pyproject.toml           # Modern Python packaging
├── LICENSE                  # MIT License
└── README.md                # You are here
```

---

## How It Works

Recon-Lite follows a **pipeline architecture** — data flows through five stages, each handled by a separate module:

```
User Input
    → validator.py  → Target (validated + DNS resolved)
    → scanner.py    → list[PortResult] (threaded TCP probes)
    → http_inspector.py → list[HttpResult] (GET + POST per web port)
    → header_analyzer.py → list[HeaderObservation] (educational notes)
    → reporter.py → Rich CLI output + optional JSON file
```

Read more in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Learn While You Build

The `docs/` folder is designed to teach you networking and HTTP from the ground up:

| Document | What You'll Learn |
|---|---|
| [CONCEPTS.md](docs/CONCEPTS.md) | TCP, ports, DNS, HTTP, HTTPS, security headers |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Why the code is structured this way |
| [DECISIONS.md](docs/DECISIONS.md) | Every design choice and what was considered |
| [EXTENDING.md](docs/EXTENDING.md) | How to add ports, headers, output formats |
| [WALKTHROUGH.md](docs/WALKTHROUGH.md) | Line-by-line guided tour of the codebase |

---

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=recon_lite
```

---

## Disclaimer

Recon-Lite is an **educational tool**. Only scan targets you have permission to scan. The tool reports *observations*, not vulnerability assessments. Always follow responsible disclosure practices and applicable laws.

---

## License

[MIT](LICENSE) — use it, learn from it, build on it.
