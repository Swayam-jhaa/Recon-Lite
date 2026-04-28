# Networking & HTTP Concepts — From the Ground Up

This document explains the core networking concepts that power Recon-Lite. Every section answers **what** something is, **how** it works, and **why** it matters for security reconnaissance.

---

## 1. What is a Network?

A **network** is a group of devices (computers, phones, servers, routers) connected together so they can exchange data. The internet is simply the largest network — billions of devices connected across the globe.

Every device on a network needs an **address** so other devices can find it. On the internet, this address is an **IP address**.

### IP Addresses (IPv4)

An IPv4 address looks like this: `93.184.216.34`

It's four numbers (called **octets**), each between 0 and 255, separated by dots. This gives us roughly 4.3 billion unique addresses.

**Why four octets?**  
Each octet is 8 bits (1 byte), so an IPv4 address is 32 bits total. 2³² = 4,294,967,296 possible addresses. We're actually running out of them, which is why IPv6 exists (128 bits, essentially unlimited addresses).

**Private vs. Public IPs**
- **Public IPs** are routable on the internet — anyone can reach them. Example: `93.184.216.34`
- **Private IPs** exist only inside local networks. Ranges: `10.x.x.x`, `172.16-31.x.x`, `192.168.x.x`
- Your home router has one public IP and assigns private IPs to your devices.

**In Recon-Lite:** The `validator.py` module uses a regex to detect whether the user typed an IP or a domain, and resolves domains to their public IP via DNS.

---

## 2. What is TCP?

**TCP (Transmission Control Protocol)** is the rules that devices follow when exchanging data reliably across a network. It sits on top of IP (hence "TCP/IP") and guarantees that data arrives completely, in order, and without corruption.

### The 3-Way Handshake

Before two devices can exchange data over TCP, they perform a **three-step handshake**:

```
Client                Server
  │                      │
  │──── SYN ────────────>│   1. "I'd like to connect"
  │                      │
  │<──── SYN-ACK ────────│   2. "OK, I acknowledge"
  │                      │
  │──── ACK ────────────>│   3. "Great, let's go"
  │                      │
  │    (connection open)  │
```

**Why does this matter for scanning?**  
A port scanner works by attempting this handshake. If the handshake completes (the server sends SYN-ACK), the port is **open** — there's a program listening. If the server sends RST (reset) instead, the port is **closed** — nothing is listening.

### Connection-Oriented vs. Connectionless

- **TCP is connection-oriented**: The handshake guarantees both sides are ready. Data is reliable.
- **UDP is connectionless**: No handshake. Data is fire-and-forget. Faster but unreliable.

Web traffic (HTTP/HTTPS) uses TCP because you need every byte of a web page to arrive correctly.

**In Recon-Lite:** The `scanner.py` module uses `socket.connect_ex()`, which performs the full 3-way handshake. This is called a **connect scan** (as opposed to a SYN scan, which requires raw sockets and root/admin privileges).

---

## 3. What is a Port?

If an IP address is the **building's street address**, a port is the **apartment number**. A single server (one IP) can run many services simultaneously — a web server on port 80, an SSH server on port 22, a database on port 5432. Ports let the OS route incoming data to the right application.

### Port Numbers

Ports are 16-bit numbers: 0 to 65,535.

| Range | Name | Description |
|---|---|---|
| 0–1023 | **Well-Known Ports** | Reserved for standard services. Assigned by IANA. |
| 1024–49151 | **Registered Ports** | Used by specific applications (e.g. MySQL on 3306) |
| 49152–65535 | **Dynamic/Ephemeral** | Assigned temporarily for outgoing connections |

### Common Well-Known Ports

| Port | Service | Protocol |
|---|---|---|
| 21 | FTP | File transfer |
| 22 | SSH | Secure remote shell |
| 25 | SMTP | Email sending |
| 53 | DNS | Domain name resolution |
| 80 | HTTP | Web traffic (unencrypted) |
| 443 | HTTPS | Web traffic (encrypted) |

### What Does "Listening" Mean?

When a program (like a web server) starts, it tells the OS: "I want to receive connections on port 80." The OS marks that port as **listening**. When a remote device connects to port 80, the OS hands the connection to that program.

A port that is **not listening** means no program has claimed it. The OS will reject connection attempts with a RST packet.

### What a Port Scan Actually Does

A port scan simply tries to connect to each port in a list and records whether the connection succeeds:

1. Create a TCP socket
2. Set a timeout (e.g. 1.5 seconds)
3. Call `connect_ex((ip, port))` — this attempts the 3-way handshake
4. If the return value is 0: the handshake completed → port is **open**
5. If the return value is non-zero: connection refused or timed out → port is **closed/filtered**
6. Close the socket

This is exactly what `scanner.py` does, parallelised across multiple threads.

**In Recon-Lite:** We scan a small set of common ports (21, 22, 80, 443 by default) and identify which ones are open. Open web ports (80, 443, 8080, etc.) trigger the HTTP inspection phase.

---

## 4. What is DNS?

**DNS (Domain Name System)** is the internet's phone book. Humans remember domain names (`example.com`), but computers communicate using IP addresses (`93.184.216.34`). DNS translates between the two.

### How Resolution Works

When you type `example.com` in a browser or in Recon-Lite:

1. **Local cache check** — Your OS checks if it already knows the IP (cached from a recent lookup)
2. **Recursive resolver** — If not cached, the request goes to your ISP's DNS server (or a public one like `8.8.8.8`)
3. **Root server** → Points to the `.com` TLD server
4. **TLD server** → Points to `example.com`'s authoritative name server
5. **Authoritative server** → Returns the actual IP address: `93.184.216.34`
6. **Cached** — The result is cached at every level for a period called the **TTL** (Time To Live)

### Why DNS Matters for Recon

- DNS reveals the IP infrastructure behind a domain
- Multiple domains can point to the same IP (shared hosting)
- DNS records can reveal mail servers (MX), name servers (NS), and other infrastructure

**In Recon-Lite:** The `validator.py` module calls `socket.gethostbyname(domain)`, which triggers the OS's DNS resolver. If resolution fails, the user gets a clear error message explaining what went wrong.

---

## 5. What is HTTP?

**HTTP (HyperText Transfer Protocol)** is the language that web browsers and web servers speak. Every web page you visit, every API call an app makes, every form you submit — they all use HTTP (or its encrypted sibling, HTTPS).

### The Request/Response Cycle

HTTP follows a simple pattern:

1. **Client sends a request** — specifying what it wants and how
2. **Server processes the request** — looks up the resource, runs code, queries a database
3. **Server sends a response** — the data plus metadata about the data

### HTTP Methods

| Method | Purpose | Example |
|---|---|---|
| **GET** | Retrieve data | Loading a web page |
| **POST** | Send data | Submitting a form or creating a resource |
| **PUT** | Replace data | Updating an entire user profile |
| **DELETE** | Remove data | Deleting an account |
| **HEAD** | Get headers only | Checking if a resource exists |

**In Recon-Lite:** We send GET requests (to see what the server returns) and POST requests (to see how the server handles incoming data). Both are captured with full metadata.

### HTTP Status Codes

The server's response always includes a 3-digit status code:

| Code Range | Meaning | Examples |
|---|---|---|
| **2xx** | Success | 200 OK, 201 Created |
| **3xx** | Redirection | 301 Moved Permanently, 302 Found |
| **4xx** | Client Error | 400 Bad Request, 403 Forbidden, 404 Not Found |
| **5xx** | Server Error | 500 Internal Server Error, 503 Service Unavailable |

A 200 means "everything worked." A 403 means "you're not allowed." A 500 means "the server broke." These codes are the first thing a recon tool should capture.

### HTTP Headers

Headers are **metadata** attached to requests and responses. They're key-value pairs that describe the content, control caching, manage security, and more.

Example response headers:
```
HTTP/1.1 200 OK
Server: nginx/1.24
Content-Type: text/html; charset=UTF-8
Content-Length: 1256
Set-Cookie: session=abc123; HttpOnly; Secure
X-Frame-Options: DENY
Strict-Transport-Security: max-age=31536000
```

**In Recon-Lite:** The `http_inspector.py` module captures all response headers, and the `header_analyzer.py` module checks for the presence or absence of security-relevant ones.

---

## 6. What is HTTPS / TLS?

**HTTPS** is HTTP wrapped in encryption via **TLS (Transport Layer Security)**. It uses port 443 instead of port 80.

### What TLS Protects

1. **Confidentiality** — The data is encrypted. Anyone intercepting the traffic sees gibberish.
2. **Integrity** — The data can't be tampered with in transit.
3. **Authentication** — The server proves its identity via a certificate signed by a trusted authority.

### Why Port 443?

Port 80 is the standard for unencrypted HTTP. Port 443 is the standard for encrypted HTTPS. When a browser sees `https://`, it connects to port 443 and initiates a TLS handshake *before* sending any HTTP data.

### The TLS Handshake (Simplified)

```
Client                Server
  │                      │
  │──── ClientHello ────>│   1. "I support these ciphers"
  │<──── ServerHello ────│   2. "Let's use this cipher + here's my cert"
  │                      │
  │  (client validates certificate)
  │                      │
  │──── Key Exchange ───>│   3. Both derive the shared encryption key
  │<──── Finished ───────│   4. "We're encrypted now"
  │                      │
  │   (encrypted HTTP)    │
```

**In Recon-Lite:** We use `verify=False` when making HTTPS requests because targets may have self-signed or expired certificates. We're doing recon, not production web browsing — we want to see what's there, even if the cert is imperfect.

---

## 7. Security Headers — What They Protect Against

HTTP response headers can significantly improve or weaken a web application's security posture. Recon-Lite checks six important ones:

### `Server`
**What it reveals:** The web server software and version (e.g. `nginx/1.24`, `Apache/2.4.52`).  
**Why it matters:** Attackers use this to find known vulnerabilities for that specific software version. Hiding or removing the Server header is a basic hardening step.

### `Content-Type`
**What it does:** Tells the browser how to interpret the response body (e.g. `text/html`, `application/json`).  
**Why it matters:** Without it, browsers may attempt **MIME sniffing** — guessing the content type. An attacker could upload a file that gets sniffed as HTML/JavaScript, enabling XSS.

### `Set-Cookie`
**What it does:** Creates cookies on the client — often used for session management.  
**Why it matters:** Cookies without `Secure`, `HttpOnly`, or `SameSite` flags are more vulnerable to theft via XSS, man-in-the-middle attacks, or CSRF.

### `X-Frame-Options`
**What it does:** Controls whether a page can be embedded in an `<iframe>`.  
**Why it matters:** Without it, attackers can embed your site in an invisible iframe on their page and trick users into clicking things they didn't intend to — this is called **clickjacking**.

### `Content-Security-Policy` (CSP)
**What it does:** Restricts which resources (scripts, styles, images) the browser can load.  
**Why it matters:** A strong CSP is one of the most effective defences against **Cross-Site Scripting (XSS)**. Without it, the browser will happily execute any script, including malicious ones injected by an attacker.

### `Strict-Transport-Security` (HSTS)
**What it does:** Tells the browser "always use HTTPS for this domain — never downgrade to HTTP."  
**Why it matters:** Without HSTS, an attacker on the same network could intercept the initial HTTP request (before the redirect to HTTPS) and strip the encryption entirely — this is called an **SSL stripping attack**.

**In Recon-Lite:** The `header_analyzer.py` module checks for each of these headers and reports whether they're present or absent, along with a beginner-friendly educational note. It **never claims vulnerabilities** — it provides observations that help you understand what you're looking at.

---

## Further Reading

- [How DNS Works (comic)](https://howdns.works/)
- [HTTP Made Really Easy](https://www.jmarshall.com/easy/http/)
- [OWASP Secure Headers Project](https://owasp.org/www-project-secure-headers/)
- [Nmap Network Scanning Guide](https://nmap.org/book/)
- [MDN Web Docs — HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP)
