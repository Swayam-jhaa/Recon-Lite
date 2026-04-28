# Recon-Lite PRD

## 1. Product Overview

**Recon-Lite** is a beginner-friendly CLI tool that combines basic port scanning with HTTP request inspection in a single workflow. It helps users identify open common ports on a target, detect web services, send HTTP GET and POST requests, and review response details such as status codes, headers, and basic security-related signals.

The project is designed as a compact but practical cybersecurity learning tool. It demonstrates core networking and web interaction concepts without becoming too large, complex, or dependent on advanced infrastructure.

## 2. Problem Statement

Beginners often learn port scanning and HTTP requests as separate exercises, which makes the learning experience fragmented and less useful. A standalone port scanner is basic, and a standalone HTTP inspector is also basic. Combined into one workflow, they form a more realistic recon-style tool that better reflects how simple security discovery works in practice.

Recon-Lite addresses this by giving users a single command-line tool that performs both network and web probing on the same target and presents the results in a readable, structured way.

## 3. Goals

- Provide a useful beginner-to-intermediate cybersecurity project.
- Combine port scanning and HTTP inspection into one workflow.
- Present results clearly in a polished CLI interface.
- Teach practical networking basics such as ports, services, HTTP methods, status codes, and headers.
- Save scan results in a structured format for later review.

## 4. Non-Goals

Recon-Lite is not intended to be:

- A replacement for Nmap or similar professional scanners.
- A full vulnerability scanner.
- A web exploitation tool.
- A graphical desktop app or web app.
- A system for aggressive scanning, stealth, or evasion.

## 5. Target Users

Primary users:

- Beginners learning cybersecurity and networking
- Students building resume projects
- Python learners looking for a practical CLI project

Secondary users:

- Entry-level bug bounty learners
- Developers who want a simple recon utility for local testing

## 6. Core User Story

As a beginner security learner, I want to enter a target host and quickly see which common ports are open, whether web services are running, and how those services respond to GET and POST requests, so I can understand basic recon workflows and networking behavior.

## 7. Product Scope

### In Scope

- Accept a target domain or IP address
- Resolve domain names to IP addresses when needed
- Scan a predefined set of common ports
- Detect whether ports appear open or closed
- Identify likely web services on HTTP and HTTPS ports
- Send HTTP GET requests to discovered web services
- Send HTTP POST requests with sample data to discovered web services
- Display response status, headers, content type, and timing
- Highlight basic security-relevant header observations
- Show results in a readable CLI layout
- Export results to a local file

### Out of Scope

- Deep banner fingerprinting
- Full protocol enumeration beyond HTTP
- Authentication handling
- Brute force features
- Exploit testing
- Large-scale concurrent internet-wide scanning

## 8. Functional Requirements

### 8.1 Target Input

The tool must accept:

- A domain name, such as `example.com`
- An IP address, such as `192.168.1.10`

The tool should validate input and show a clear error message for invalid targets.

### 8.2 Port Scanning

The tool must scan a small set of common ports by default:

- 21
- 22
- 80
- 443

Optional extended ports may include:

- 8080
- 8000
- 3000
- 8443

For each port, the tool should show one of the following states:

- Open
- Closed
- Timed out
- Error

### 8.3 Service Identification

The tool should detect likely web services on open ports, especially:

- HTTP on port 80
- HTTPS on port 443
- Other web-like services on alternate ports such as 8080 or 3000

### 8.4 HTTP Request Inspection

For any detected web service, the tool must:

- Send a GET request
- Send a POST request with sample payload data
- Capture the HTTP status code
- Capture response headers
- Capture the response content type
- Capture response time

### 8.5 Basic Header Analysis

The tool should inspect common response headers and report useful observations, such as:

- `Server`
- `Content-Type`
- `Set-Cookie`
- `X-Frame-Options`
- `Content-Security-Policy`
- `Strict-Transport-Security`

The tool should not claim vulnerabilities. It should present these as basic observations or potential configuration signals.

### 8.6 CLI Output

The command-line interface should be clean, readable, and structured. Output should separate sections clearly, such as:

- Target information
- Port scan results
- HTTP inspection results
- Header observations
- Summary

The CLI should use colored output or visual indicators to improve readability.

### 8.7 Report Export

The tool should be able to save results locally in at least one structured format, preferably:

- JSON

A plain text report may also be included for convenience.

## 9. User Experience Requirements

The CLI should be simple enough for beginners to use without reading a long manual. The default experience should work with one command and minimal flags.

Example usage:

```bash
python recon_lite.py example.com
```

Optional flags may include:

```bash
python recon_lite.py example.com --ports 80,443,8080 --output report.json --verbose
```

The tool should avoid clutter and should explain errors in plain language.

## 10. Suggested Feature Set

### Must Have

- Domain/IP input
- Common port scan
- HTTP GET inspection
- HTTP POST inspection
- Response headers and status display
- Clean CLI formatting
- JSON export

### Nice to Have

- Colored terminal output
- Response time display
- Custom port list input
- Verbose mode
- Threaded scanning for faster results
- Simple banner grabbing for open ports

## 11. Non-Functional Requirements

### Performance

- Scan should complete quickly on small port sets.
- Timeouts should prevent the tool from hanging on unreachable targets.

### Reliability

- Handle invalid input gracefully.
- Handle network timeouts and connection errors without crashing.
- Continue scanning even if one port or request fails.

### Usability

- Output must be easy to read.
- Errors must be understandable to beginners.
- Default behavior should require little or no configuration.

## 12. High-Level Workflow

1. User enters a target.
2. Tool validates the target.
3. Tool scans the selected ports.
4. Tool identifies likely web services.
5. Tool sends HTTP GET and POST requests where applicable.
6. Tool analyzes response headers and status codes.
7. Tool prints a summary and optionally saves a report.

## 13. Success Criteria

Recon-Lite is successful if:

- It runs cleanly from the command line.
- It produces readable recon results.
- It combines scanning and HTTP inspection in one flow.
- It helps a beginner explain basic networking and HTTP concepts confidently.
- It looks polished enough for a GitHub portfolio project.

## 14. Future Scope

Possible future improvements include:

- Subdomain discovery
- Directory enumeration
- TLS certificate inspection
- More detailed service fingerprinting
- Plugin-based architecture
- GUI version

## 15. Final Product Positioning

Recon-Lite is a small but practical recon utility for beginners who want to understand how basic network scanning and HTTP probing fit together. It is intentionally limited in scope, but the combined workflow makes it more meaningful than two separate toy scripts.
