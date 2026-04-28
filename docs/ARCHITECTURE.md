# Architecture — Why the Code is Structured This Way

This document explains the design philosophy behind Recon-Lite's code structure. Every architectural decision is intentional — there are no accidents in how the modules are organised, how data flows, or which libraries we chose.

---

## The Pipeline Pattern

Recon-Lite is structured as a **linear pipeline** — data flows forward through five stages, each handled by a separate module:

```
                    ┌─────────────┐
User Input ────────>│ validator.py │─── Target ──────┐
                    └─────────────┘                  │
                                                     ▼
                                              ┌─────────────┐
                                              │  scanner.py  │─── list[PortResult]
                                              └─────────────┘          │
                                                                       ▼
                                              ┌──────────────────┐
                    (only open web ports) ────>│ http_inspector.py│─── list[HttpResult]
                                              └──────────────────┘          │
                                                                            ▼
                                              ┌───────────────────┐
                                              │ header_analyzer.py│─── list[HeaderObservation]
                                              └───────────────────┘          │
                                                                             ▼
                                              ┌──────────────┐
                    All results ─────────────>│  reporter.py  │─── CLI output + JSON
                                              └──────────────┘
```

### Why a Pipeline?

**1. Matches the real-world workflow.**  
The PRD describes a 7-step recon workflow: validate → scan → identify web services → send HTTP → analyse headers → display → export. The pipeline mirrors this exactly — each stage maps to one module.

**2. Each stage is independently testable.**  
You can test `scanner.py` without any HTTP code. You can test `header_analyzer.py` without a network connection. The stages don't depend on each other's internals — only on the dataclass contracts.

**3. Easy to extend.**  
Want to add banner grabbing? Insert a new stage between `scanner` and `http_inspector`. Want to add TLS certificate inspection? Insert it after `http_inspector`. The pipeline grows by adding stages, not by modifying existing ones.

**4. Failures don't cascade.**  
If HTTP inspection fails on one port, the scanner results are already complete and unchanged. Each stage handles its own errors internally and passes structured results downstream.

---

## Why Dataclasses Over Dicts

Every stage communicates through **typed dataclasses** defined in `models.py`:

```python
@dataclass
class PortResult:
    port: int
    state: str              # "open", "closed", "timeout", "error"
    service_name: str
    is_web: bool
```

### Why not just pass dicts around?

With dicts, you'd write `result["port"]`. Typo it as `result["prot"]`? No error until runtime — maybe not until a demo. With dataclasses, `result.prot` is caught immediately by your IDE and by type checkers.

Dataclasses also give you:
- **Auto-generated `__init__`** — no boilerplate constructors
- **Auto-generated `__repr__`** — readable debug output
- **`dataclasses.asdict()`** — instant JSON serialisation
- **Type hints** — IDE auto-complete, documentation, and safety

### Why not Pydantic?

Pydantic is excellent for validation-heavy use cases (API input parsing, config management). But Recon-Lite doesn't need runtime validation — we validate input once in `validator.py` and trust the internal pipeline. Dataclasses are stdlib, zero-dependency, and sufficient.

---

## Why Threading Over Async

Port scanning benefits from parallelism — scanning 8 ports sequentially takes 8 × 1.5s = 12 seconds. With threads, all 8 ports are probed simultaneously and the scan completes in ~1.5 seconds.

We use `concurrent.futures.ThreadPoolExecutor`:

```python
with ThreadPoolExecutor(max_workers=10) as pool:
    futures = {pool.submit(_scan_single_port, ip, port, timeout): port
               for port in ports}
    for future in as_completed(futures):
        results.append(future.result())
```

### Why not `asyncio`?

`asyncio` would work, but:

1. **Mental model complexity.** Beginners struggle with `async/await`, event loops, and the difference between `asyncio.open_connection` and `socket.connect`. Threads are conceptually simpler: "this function runs in a background thread, it returns when it's done."

2. **No real advantage at this scale.** `asyncio` shines when you have thousands of concurrent connections (web servers, chat systems). For ≤ 12 ports, the overhead difference is negligible.

3. **`concurrent.futures` is stdlib.** No extra imports, no event loop management, no `asyncio.run()` boilerplate.

If Recon-Lite grew to scan thousands of ports or hundreds of URLs simultaneously, switching to `asyncio` would be justified. At current scale, threads are the pragmatic choice.

---

## Why `rich` Over Raw `print()`

Compare:

```
# Raw print
Port 80: OPEN (HTTP)
Port 443: OPEN (HTTPS)
Port 22: CLOSED (SSH)
```

vs. a Rich table with colour-coded states, aligned columns, box-drawn borders, and section headers. The visual difference is enormous — and for a portfolio project, first impressions matter.

`rich` provides:
- **`Table`** — Aligned columns with borders
- **`Panel`** — Boxed content with titles
- **`Progress`** — Spinners and progress bars
- **`Text`** — Styled text with colour and formatting
- **`Console`** — Output management with width detection

All of this for one `pip install rich` — no configuration, no templating engine, no CSS. The library is stable, well-maintained, and has 50k+ GitHub stars.

---

## Why Separate Modules (Not One Big File)

Each module in Recon-Lite fits on approximately one screen (~80–120 lines of code). This has several benefits:

**1. Navigability.** Opening `header_analyzer.py` immediately shows you everything about header analysis. There's no scrolling past 500 lines of unrelated port scanning code.

**2. Git diffs.** When you change HTTP inspection logic, only `http_inspector.py` shows up in the diff. Reviewers can focus on what actually changed.

**3. Testability.** Each test file maps to one source module. `test_scanner.py` only imports `scanner.py`. Tests are focused and fast.

**4. Ownership.** In a team, different people can work on different modules without merge conflicts.

**5. Learning.** A beginner reading the codebase can understand it one file at a time, building mental models incrementally.

---

## Error Handling Strategy

Recon-Lite follows a **catch-at-boundaries** approach:

- **Internal modules never raise.** `scanner.py`, `http_inspector.py`, and `header_analyzer.py` all catch exceptions internally and store them in the result objects (`PortResult.state = "error"`, `HttpResult.error = "Connection refused"`).

- **The orchestrator catches validation errors.** `__main__.py` wraps `validate_target()` in a try/except and displays a clean error message via Rich.

- **No bare `except:` clauses.** Every exception handler catches a specific type (`socket.timeout`, `requests.ConnectionError`, `ValueError`).

### Why?

Because the pipeline must **keep running** even when individual operations fail. If port 22 times out, we still want to scan port 80. If an HTTP GET fails, we still want to try the POST. Storing errors in result objects lets the reporter display them cleanly alongside successful results.

---

## The Constants File

All tunable values live in `constants.py`:

- Port lists
- Service name mappings
- Timeout values
- Thread pool size
- Security header definitions with educational notes

### Why centralise constants?

**1. Single source of truth.** If you want to change the port timeout from 1.5s to 2.0s, you change it in one place.

**2. Easy extension.** Adding a new port to scan means adding one line to `DEFAULT_PORTS` or `EXTENDED_PORTS`. Adding a new security header to check means adding one entry to `SECURITY_HEADERS`.

**3. Documentation.** The constants file serves as a reference for what the tool checks and how it's configured. Every constant has a docstring explaining its purpose.

---

## Summary of Architectural Decisions

| Decision | Alternative | Why We Chose This |
|---|---|---|
| Pipeline pattern | Monolith, OOP class hierarchy | Maps to PRD workflow, testable, extensible |
| Dataclasses | Raw dicts, Pydantic | Typed, stdlib, sufficient for internal contracts |
| ThreadPoolExecutor | asyncio, sequential | Simple, sufficient at ≤12 ports, beginner-friendly |
| `rich` library | Raw print, `colorama`, `tabulate` | Professional output with minimal code |
| Separate modules | Single file, 2-3 large files | Navigable, testable, git-friendly |
| Catch-at-boundaries | Let exceptions propagate | Pipeline keeps running despite individual failures |
| Centralised constants | Hardcoded values in modules | Single source of truth, easy to extend |
