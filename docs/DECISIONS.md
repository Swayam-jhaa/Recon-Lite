# Decision Log

Every design decision made during the Recon-Lite brainstorming session is recorded here with alternatives considered and the rationale for the final choice.

This log exists so that future maintainers (including future-you) understand **why** things are the way they are — not just what they are.

---

## Decision 1: Package Structure with `__main__.py`

**What was decided:** Organise the project as a Python package (`recon_lite/` directory with `__init__.py` and `__main__.py`) rather than a single script.

**Alternatives considered:**
- **Single-file script (`recon_lite.py`):** Simpler filesystem, works with `python recon_lite.py target`. But all logic in one file — poor separation, hard to test, not portfolio-quality.
- **Multiple scripts without packaging:** Separate files but no `__init__.py`, no `pip install`, no proper imports. Fragile.

**Why this option:**  
The tool has 4 distinct responsibilities (scanning, HTTP, headers, reporting) that map cleanly to separate modules. A package structure enables proper imports, `pip install -e .` for development, and a clean `python -m recon_lite` invocation. For a GitHub portfolio project, clean project structure signals professionalism.

---

## Decision 2: `requests` + `rich` as Dependencies

**What was decided:** Use the `requests` library for HTTP calls and the `rich` library for terminal output.

**Alternatives considered:**
- **stdlib-only (`urllib.request` + ANSI escape codes):** Zero dependencies, but `urllib`'s API is verbose and error handling is awkward. Raw ANSI codes are fragile across terminals and don't support tables/panels.
- **`httpx`:** Modern async HTTP client. More complex API than `requests`, and we don't need async.
- **`colorama` + `tabulate`:** Two separate libraries for colour and tables. `rich` does both plus panels, spinners, and progress bars.

**Why this option:**  
`requests` has the cleanest HTTP API in the Python ecosystem — `.get()`, `.post()`, `.elapsed`, `.headers` — everything maps directly to what we're capturing. `rich` provides professional terminal output (tables, panels, colours, spinners) for a single dependency. Together they give us the best output quality with minimal complexity.

---

## Decision 3: `argparse` for CLI

**What was decided:** Use Python's built-in `argparse` module for command-line argument parsing.

**Alternatives considered:**
- **`click`:** Decorator-based CLI framework. Clean API but adds a dependency for functionality we barely need.
- **`typer`:** Modern CLI framework built on `click`. Type-hint driven. Pairs well with `rich` but adds two dependencies for simple argument parsing.

**Why this option:**  
Recon-Lite has exactly 4 flags (`--ports`, `--extended`, `--output`, `--verbose`) and 1 positional argument. `argparse` handles this trivially with zero extra dependencies. The beginner audience is more likely to have seen `argparse` in tutorials.

---

## Decision 4: `ThreadPoolExecutor` for Scanning

**What was decided:** Parallel port scanning via `concurrent.futures.ThreadPoolExecutor`.

**Alternatives considered:**
- **Sequential scanning:** Simplest code, but 8 ports × 1.5s timeout = 12 seconds. Unacceptable UX.
- **`asyncio`:** Native coroutines with `asyncio.open_connection`. True concurrency on a single thread. But adds async/await complexity throughout the call chain.
- **`multiprocessing`:** Process-level parallelism. Overkill for I/O-bound socket operations.

**Why this option:**  
`ThreadPoolExecutor` provides genuine parallelism for I/O-bound work (network sockets) with a simple, synchronous-looking API. The `submit()` → `as_completed()` pattern is easy to understand. 10 worker threads is more than enough for ≤12 ports.

---

## Decision 5: Dataclasses for Data Contracts

**What was decided:** All inter-module communication uses `@dataclass` classes defined in `models.py`.

**Alternatives considered:**
- **Raw dictionaries:** `{"port": 80, "state": "open"}`. No type checking, no IDE auto-complete, typos become runtime bugs.
- **Pydantic models:** Full runtime validation, JSON schema generation. Powerful but adds a dependency and complexity we don't need for internal contracts.
- **NamedTuples:** Immutable, typed. But no default values, no mutable fields, awkward for complex structures.

**Why this option:**  
Dataclasses are stdlib (no dependency), typed (IDE support), and provide `dataclasses.asdict()` for free JSON serialisation. They're the right tool when you need typed contracts without runtime validation overhead.

---

## Decision 6: Pipeline Architecture

**What was decided:** Structure the tool as a linear data pipeline where each stage transforms input into output.

**Alternatives considered:**
- **Monolith:** All logic in one `def main()`. Quick to write, impossible to maintain or test.
- **OOP class hierarchy:** `Scanner`, `Inspector`, `Analyzer` classes with inheritance. Adds abstraction layers that don't provide value at this scale.
- **Event-driven:** Modules communicate via events/callbacks. Massive overkill.

**Why this option:**  
The PRD describes a 7-step sequential workflow. A pipeline maps this 1:1. Each stage is a function that takes typed input and returns typed output. No classes, no inheritance, no callbacks — just functions and data.

---

## Decision 7: Python 3.10+

**What was decided:** Require Python 3.10 or higher.

**Alternatives considered:**
- **Python 3.8:** Widest compatibility. But no `X | Y` union syntax, no structural pattern matching, no `ParamSpec`.
- **Python 3.12:** Latest features. But excludes users on slightly older systems or school computers.

**Why this option:**  
Python 3.10 gives us the `str | None` union syntax (cleaner than `Optional[str]`) and has been available since October 2021 — over 4 years. It's widely available while still being modern.

---

## Decision 8: `pytest` for Testing

**What was decided:** Use `pytest` as the test framework.

**Alternatives considered:**
- **`unittest`:** Stdlib, always available. But verbose — every test needs a class, `self.assertEqual()` instead of `assert`, no fixtures.
- **No tests:** Saves time initially. But for a portfolio project, tests signal engineering discipline.

**Why this option:**  
`pytest` uses plain `assert` statements, auto-discovers tests, provides fixtures (`tmp_path`, etc.), and has a rich plugin ecosystem. It's the industry standard for Python projects. Including tests makes the project credible as a portfolio piece.

---

## Decision 9: Deep `docs/` Folder

**What was decided:** Create a comprehensive `docs/` directory with 5 documents explaining concepts, architecture, decisions, extensions, and a code walkthrough.

**Alternatives considered:**
- **Inline comments only:** Explains *what* the code does but not *why* or the broader concepts.
- **Single README:** Tries to cover everything in one file. Gets unwieldy past ~500 lines.
- **Wiki:** External documentation. Harder to version alongside code.

**Why this option:**  
User requirement — the documentation is the educational backbone of the project. Five focused documents are easier to navigate than one massive file. They live in the repo so they version with the code.

---

## Decision 10: Observations, Not Vulnerability Claims

**What was decided:** The header analyzer reports *observations* ("X-Frame-Options is not set") rather than vulnerability claims ("The site is vulnerable to clickjacking").

**Alternatives considered:**
- **Severity ratings (Low/Medium/High):** Implies vulnerability assessment capability we don't have.
- **CVE references:** Implies comprehensive vulnerability scanning we're not doing.

**Why this option:**  
The PRD explicitly states: "The tool should not claim vulnerabilities." Observations are educational and accurate. Vulnerability claims without proper validation would be misleading and potentially harmful.
