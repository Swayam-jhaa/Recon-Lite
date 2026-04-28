# Code Walkthrough — What Happens When You Run Recon-Lite

This document is a guided tour through the Recon-Lite codebase. We'll trace exactly what happens when you type:

```bash
python -m recon_lite example.com --extended --output report.json
```

Every function call, every data transformation, every decision point — explained step by step.

---

## Step 0: How `python -m recon_lite` Works

When you run `python -m recon_lite`, Python looks for `recon_lite/__main__.py` and executes it. The last line of that file is:

```python
if __name__ == "__main__":
    main()
```

This calls the `main()` function, which is the pipeline orchestrator.

---

## Step 1: Parse Command-Line Arguments

```python
parser = _build_parser()
args = parser.parse_args()
```

`_build_parser()` creates an `argparse.ArgumentParser` with:
- `target` — positional argument: `"example.com"`
- `--extended` — flag: `True` (we passed `-e`)
- `--output` — string: `"report.json"`

After parsing, `args.target = "example.com"`, `args.extended = True`, `args.output = "report.json"`.

---

## Step 2: Print the Banner

```python
print_banner()
```

`reporter.py`'s `print_banner()` renders a styled ASCII box using `rich.text.Text`:

```
╔══════════════════════════════════════════╗
║          ⚡ RECON-LITE ⚡               ║
║     Port Scanner + HTTP Inspector       ║
║              v1.0.0                      ║
╚══════════════════════════════════════════╝
```

Rich handles colour and styling — `"bold cyan"` for borders, `"bold white"` for the title.

---

## Step 3: Build the Port List

```python
ports = list(DEFAULT_PORTS)        # [21, 22, 80, 443]
if args.extended:
    ports.extend(EXTENDED_PORTS)   # + [8080, 8000, 3000, 8443]
# ports = [21, 22, 80, 443, 8080, 8000, 3000, 8443]
```

Both lists come from `constants.py`. The `--extended` flag adds the alternate web ports.

---

## Step 4: Validate the Target

```python
target = validate_target(args.target)
```

Inside `validator.py`, the function:

1. **Strips whitespace:** `"example.com"` → `"example.com"`
2. **Checks against IPv4 regex:** `^(?:(?:25[0-5]|...)...` — no match (it's a domain)
3. **Checks against domain regex:** `^(?!-)[A-Za-z0-9-]{1,63}...` — match!
4. **Resolves DNS:** `socket.gethostbyname("example.com")` → `"93.184.216.34"`
5. **Returns:**

```python
Target(
    raw_input="example.com",
    ip_address="93.184.216.34",
    hostname="example.com",
    is_domain=True,
)
```

If DNS resolution fails, a `ValueError` is raised with a clear message. The orchestrator catches it and prints it via Rich.

---

## Step 5: Display Target Info

```python
print_target_info(target)
```

`reporter.py` renders a Rich `Panel`:

```
╭──── 🎯 Target ────╮
│ Input:   example.com │
│ Host:    example.com │
│ IP:      93.184.216.34 │
╰────────────────────────╯
```

---

## Step 6: Scan Ports (Threaded)

```python
port_results = scan_ports(target.ip_address, ports)
```

Inside `scanner.py`:

1. **Create a thread pool** with 10 workers:
   ```python
   ThreadPoolExecutor(max_workers=10)
   ```

2. **Submit one task per port:**
   ```python
   pool.submit(_scan_single_port, "93.184.216.34", 80, 1.5)
   pool.submit(_scan_single_port, "93.184.216.34", 443, 1.5)
   # ... 6 more
   ```

3. **Each worker calls `_scan_single_port()`:**
   ```python
   sock = socket.socket(AF_INET, SOCK_STREAM)
   sock.settimeout(1.5)
   errno = sock.connect_ex(("93.184.216.34", 80))
   # errno == 0 → "open"
   # errno != 0 → "closed"
   ```

   At the OS level, `connect_ex()` attempts the TCP 3-way handshake:
   - Sends SYN to `93.184.216.34:80`
   - If the server responds with SYN-ACK → handshake completes → returns 0 (open)
   - If the server responds with RST → returns non-zero (closed)
   - If no response within 1.5s → `socket.timeout` exception (timeout)

4. **Collect results** via `as_completed()` — results arrive as threads finish
5. **Sort by port number** for predictable output

Result:
```python
[
    PortResult(port=21,   state="closed", service_name="FTP",       is_web=False),
    PortResult(port=22,   state="closed", service_name="SSH",       is_web=False),
    PortResult(port=80,   state="open",   service_name="HTTP",      is_web=True),
    PortResult(port=443,  state="open",   service_name="HTTPS",     is_web=True),
    PortResult(port=3000, state="closed", service_name="HTTP-Alt",  is_web=True),
    PortResult(port=8000, state="closed", service_name="HTTP-Alt",  is_web=True),
    PortResult(port=8080, state="closed", service_name="HTTP-Proxy",is_web=True),
    PortResult(port=8443, state="closed", service_name="HTTPS-Alt", is_web=True),
]
```

---

## Step 7: Display Port Results

```python
print_port_results(port_results)
```

`reporter.py` builds a Rich `Table`:

```
┌─── 🔍 Port Scan Results ───┐
│ Port │ State  │ Service    │ Web │
│   21 │ CLOSED │ FTP        │  —  │
│   22 │ CLOSED │ SSH        │  —  │
│   80 │ OPEN   │ HTTP       │ 🌐  │
│  443 │ OPEN   │ HTTPS      │ 🌐  │
│ 3000 │ CLOSED │ HTTP-Alt   │  —  │
│ ...  │ ...    │ ...        │ ... │
└──────────────────────────────────┘
```

States are colour-coded: green for OPEN, red for CLOSED, yellow for TIMEOUT.

---

## Step 8: Filter Web Ports

```python
web_ports = [r for r in port_results if r.is_web and r.state == "open"]
# [PortResult(port=80, ...), PortResult(port=443, ...)]
```

Only open web ports proceed to HTTP inspection. Non-web ports (FTP, SSH) and closed web ports are skipped.

---

## Step 9: HTTP Inspection

```python
http_results = inspect_http(target, web_ports)
```

Inside `http_inspector.py`, for each open web port:

1. **Build the URL:**
   - Port 80 → `"http://example.com/"` (default port, omitted from URL)
   - Port 443 → `"https://example.com/"` (default port, omitted from URL)
   - Port 8080 → `"http://example.com:8080/"` (non-default, included)

2. **Send GET request:**
   ```python
   resp = requests.get("http://example.com/", timeout=5.0, verify=False)
   ```
   Captures: `status_code=200`, `headers={...}`, `elapsed=42ms`

3. **Send POST request:**
   ```python
   resp = requests.post("http://example.com/", json={"test": "recon-lite"}, ...)
   ```
   Captures: `status_code=405` (Method Not Allowed is common)

4. **If anything fails** (timeout, connection error, SSL error), the error message is stored in `HttpResult.error` and the pipeline continues.

---

## Step 10: Header Analysis

```python
header_observations = analyze_headers(http_results)
```

Inside `header_analyzer.py`:

1. **Filter to GET responses only** (POST responses typically have the same headers)
2. **Skip failed requests** (no headers to check)
3. **For each security header in `SECURITY_HEADERS`:**
   - Check if it's present in the response headers (case-insensitive)
   - Generate an educational note from the constants
4. **Return observations**

Example:
```python
HeaderObservation(
    header="X-Frame-Options",
    present=True,
    value="DENY",
    note="X-Frame-Options is set — this helps prevent clickjacking..."
)
```

---

## Step 11: Display HTTP Results and Header Observations

```python
print_http_results(http_results)
print_header_observations(header_observations)
```

HTTP results render as individual panels:
```
╭── GET http://example.com/ ──╮
│ Status:        200           │
│ Content-Type:  text/html     │
│ Response Time: 42 ms         │
╰──────────────────────────────╯
```

Header observations render as a table:
```
┌── 🛡️ Security Header Observations ──┐
│ Header            │ Status    │ ...  │
│ Server            │ ✅ SET    │ ...  │
│ X-Frame-Options   │ ✅ SET    │ ...  │
│ HSTS              │ ❌ MISSING│ ...  │
└──────────────────────────────────────┘
```

---

## Step 12: Build the Report

```python
report = ScanReport(
    target=target,
    port_results=port_results,
    http_results=http_results,
    header_observations=header_observations,
    scan_duration=time.monotonic() - scan_start,
    timestamp=datetime.now(timezone.utc).isoformat(),
)
```

Everything is aggregated into a single `ScanReport` dataclass. This is the final data structure that powers both the CLI summary and the JSON export.

---

## Step 13: Print Summary

```python
print_summary(report)
```

```
╔══── 📊 Scan Summary ──══╗
║ Scan completed in:  2.34s ║
║ Ports scanned:      8     ║
║ Open ports:         2     ║
║ Web services:       2     ║
║ HTTP requests:      4/4   ║
╚══════════════════════════╝
```

---

## Step 14: Export JSON

```python
if args.output:
    export_json(report, args.output)
```

`reporter.py`'s `export_json()`:
1. Converts the `ScanReport` to a dict via `dataclasses.asdict(report)`
2. Writes it to `report.json` via `json.dump(data, f, indent=2)`
3. Prints a confirmation message

The JSON file is fully structured and can be parsed by other tools, scripts, or dashboards.

---

## The Complete Data Flow

```
"example.com"
    ↓ (string)
validator.py → Target(ip="93.184.216.34", hostname="example.com")
    ↓ (Target)
scanner.py → [PortResult(80, "open"), PortResult(443, "open"), ...]
    ↓ (list[PortResult])
http_inspector.py → [HttpResult(GET, 200, ...), HttpResult(POST, 405, ...), ...]
    ↓ (list[HttpResult])
header_analyzer.py → [HeaderObservation("Server", present=True, ...), ...]
    ↓ (list[HeaderObservation])
reporter.py → 🖥️ Rich CLI output + 📁 report.json
```

Every arrow is a typed dataclass. Every stage is independently testable. Every error is captured, not thrown.

That's Recon-Lite.
