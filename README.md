# Unit Conversion Service — TCP and UDP Socket Programming

| | |
|---|---|
| **Name** | Afruzbek Numonov |
| **Email** | an874s@missouristate.edu |
| **Class** | CSC 565 — Computer Networking |
| **Date** | October 16, 2026 |
| **Assignment** | TCP and UDP Application Programming |

This service provides a way to convert measurements between different units: kilometers to miles, kilograms to pounds, and Celsius to Fahrenheit. 

Here are the steps to use it:

1. **Client Request**: The client, called Convert, initiates the process by sending a request to the server, specifying what conversion is needed.
  
2. **Server Processing**: The server takes care of all the validation and computation required for the conversion. It ensures that the request is valid and performs the necessary calculations.

3. **Client Response**: After processing the request, the server sends back the result, and the client prints this response for the user to see.

For developers, there are two full implementations available:
- **TCP Implementation**: This version uses the TCP protocol for stable connections.
- **UDP Implementation**: This version uses UDP, and it includes features like timeouts and retransmission to handle any potential loss of data, which is particularly useful for more advanced handling.

```
$ ./Convert localhost 100 km mi
100 km is 62.14 mi
$ ./Convert -u localhost 100 F C
100F is 37.78C
```

---

## 1. Submitted files

| File | Description |
|---|---|
| `TCPServer` | TCP server (executable). Multithreaded, persistent; one thread per connection. |
| `TCPClient` | TCP client (executable). Connects, sends one request, prints the reply. |
| `UDPServer` | UDP server (executable). Persistent `recvfrom` loop. Optional `--drop P` to simulate packet loss for testing. |
| `UDPClient` | UDP client (executable). Sends request, waits with timeout, retransmits with exponential backoff, matches replies by request id. |
| `Convert` | Small shell launcher so the client can be run as `Convert …` (TCP by default, `-u` for UDP). It only runs `TCPClient`/`UDPClient`. |
| `conversion.py` | Server-side module used by both servers: protocol constants, request parsing/validation, and the conversion formulas. **Not imported by any client.** |
| `client_common.py` | Client-side helpers used by both clients: argument parsing, building the request line, formatting the reply. Contains no conversion code. |
| `run_samples.sh` | Test script that starts all servers, runs every test case and writes `Sample.txt`. |
| `Sample.txt` | Captured output of `run_samples.sh` (client output **and** server logs). |
| `README.md` | This file. |

---

## 2. Compilation and execution

The programs are written in **Python 3** (tested with Python 3.13; any Python ≥ 3.6
works). Python is interpreted, so there is **no compilation step**. Each of the four
programs is an executable script with a `#!/usr/bin/env python3` line and uses only
the standard library (`socket`, `threading`, …).

```sh
unzip Afruzbek_Numonov.zip && cd Afruzbek_Numonov
chmod +x TCPServer TCPClient UDPServer UDPClient Convert run_samples.sh   # if needed
```

Keep all files in the same directory (the programs import `conversion.py` /
`client_common.py` from their own folder). If `./TCPServer` does not run on your
system, use `python3 TCPServer` instead — the same applies to every program.

### Choosing a port
The default port is **13579** (range 13000–14000). Check it is free first:

```sh
netstat -an | grep 13579          # no output = port is free
# on newer Linux without netstat:  ss -tuln | grep 13579
```

If it is busy, start the server with another port in the range and pass the same
port as the last argument to the client. The server prints a clear error (with this
`netstat` hint) if it cannot bind the port.

### Running the TCP version
```sh
./TCPServer                 # or: ./TCPServer 13600
# in another terminal:
./TCPClient localhost 100 km mi            # -> 100 km is 62.14 mi
./TCPClient 192.168.1.20 212 lb kg         # by IP address
./TCPClient myserver.mynet.com 100 F C 13600
```

### Running the UDP version
```sh
./UDPServer                 # or: ./UDPServer 13600
./UDPClient localhost 212 lb kg            # -> 212 lb is 96.16 kg

# To see retransmission in action, run a "lossy" server that drops 50% of requests:
./UDPServer 13580 --drop 0.5
./UDPClient localhost 10 km mi 13580
```

### Using the `Convert` name
```sh
./Convert localhost 100 km mi          # uses TCPClient
./Convert -u localhost 100 km mi       # uses UDPClient
# or put the folder on your PATH / make an alias:  alias Convert=$PWD/TCPClient
```

### Client usage
```
Convert <server-host-or-ip> <value> <from-unit> <to-unit> [port]
```
* Units (case-insensitive): `km`, `mi`, `kg`, `lb`, `C`, `F`. Long names such as
  `miles`, `pounds`, `celsius` are also accepted.
* Supported pairs: `km↔mi`, `kg↔lb`, `C↔F`.
* Exit status: `0` success, `1` error reported by server or network failure,
  `2` bad command-line usage.

Servers run until stopped with **Ctrl+C**. Each server logs every request and reply.

### Regenerating the sample output
```sh
./run_samples.sh            # starts servers on 13579/13580, writes Sample.txt, stops them
```

---

## 3. Protocol description — "UCP/1.0" (Unit Conversion Protocol)

### 3.1 General rules
* Plain **ASCII text**, one message per line, terminated by `\n` (LF). A trailing
  `\r` is tolerated. Fields are separated by one or more spaces.
* The same message format is used over **TCP** and **UDP**.
  * **TCP:** a client opens a connection, sends one or more request lines and reads
    exactly one response line per request, in order. The server closes the
    connection when the client closes its side or after 10 s of inactivity.
    (Our `TCPClient` sends one request and then half-closes the connection.)
  * **UDP:** one request = one datagram; one response = one datagram sent back to
    the address/port the request came from. The trailing newline is optional.
* Maximum request size: **512 bytes**. Longer requests are rejected with error 413.
* Keywords (`CONVERT`) are case-insensitive; units are case-insensitive.

### 3.2 Request
```
CONVERT <request-id> <value> <from-unit> <to-unit>\n
```
| Field | Meaning |
|---|---|
| `request-id` | Unsigned decimal integer, 1–10 digits, chosen by the client (random). Echoed in the reply so the client can match a reply to its request — essential for UDP retransmissions. |
| `value` | Decimal number, may be negative or use exponent notation (`-40`, `98.6`, `1.5e3`). |
| `from-unit`, `to-unit` | One of `km mi kg lb C F` (aliases accepted). |

### 3.3 Responses
Success:
```
OK <request-id> <value> <from-unit> <result> <to-unit>\n
```
`value` and `result` are rounded to 2 decimal places (trailing zeros dropped);
units are returned in canonical form (`km mi kg lb C F`).

Failure:
```
ERR <request-id> <code> <human-readable message>\n
```
If the request was too broken to contain a valid id, `request-id` is `0`.

| Code | Meaning | Example cause |
|---|---|---|
| 400 | Bad format | wrong number of fields, not `CONVERT`, non-numeric id, not ASCII |
| 401 | Bad value | `abc`, `nan`, `1e999` (infinity) |
| 402 | Unknown unit | `m`, `ft` |
| 403 | Unsupported conversion | `km → kg` (different quantities), `C → C` |
| 404 | Value out of range | negative length or weight; temperature below absolute zero (−273.15 °C / −459.67 °F) |
| 413 | Request too long | more than 512 bytes |
| 500 | Internal server error | safety net; should never occur |

### 3.4 Example exchanges
```
C→S  CONVERT 4182 100 km mi
S→C  OK 4182 100 km 62.14 mi

C→S  CONVERT 77 212 lb kg
S→C  OK 77 212 lb 96.16 kg

C→S  CONVERT 9001 -3 kg lb
S→C  ERR 9001 404 A weight cannot be negative

C→S  hello
S→C  ERR 0 400 Expected: CONVERT <id> <value> <from> <to>
```

### 3.5 Conversion formulas (server side)
| From → To | Formula |
|---|---|
| km → mi | mi = km ÷ 1.609344 |
| mi → km | km = mi × 1.609344 |
| kg → lb | lb = kg ÷ 0.45359237 |
| lb → kg | kg = lb × 0.45359237 |
| C → F | F = C × 9/5 + 32 |
| F → C | C = (F − 32) × 5/9 |

### 3.6 UDP reliability (client side)
UDP may lose either the request or the reply. The UDP client therefore:
1. Sends the request and waits **1 s** for a reply.
2. If nothing arrives, it **retransmits the identical datagram** (same request id)
   and doubles the wait time, capped at 4 s: waits are 1, 2, 4, 4, 4 s.
3. Any reply whose request id does not match is ignored (e.g. a late reply to an
   earlier request).
4. After **5 transmissions** with no reply (~15 s) it prints an error and exits
   with status 1.

Requests are **idempotent** (converting the same value twice yields the same
answer), so the server needs no duplicate-detection state: if a reply was lost and
the client retransmits, the server simply answers again. The server's `--drop P`
option discards a random fraction `P` of incoming datagrams so that this behaviour
can be demonstrated (see section 6 of `Sample.txt`).

### 3.7 Robustness (server side)
* `conversion.handle_request()` validates every field and converts every problem
  into an `ERR` reply; it never raises. A final `except Exception` acts as a
  safety net and returns `ERR 500`.
* The TCP server gives each connection its own thread, applies an idle timeout,
  survives clients that disconnect abruptly, and handles oversized lines by
  replying `ERR 413` and discarding the rest of that line.
* The UDP server catches socket errors in its loop and continues serving.
* Neither server exits after a request; both run until stopped.

---

## 4. Testing

`Sample.txt` demonstrates every feature, produced by `run_samples.sh`:
1. Valid TCP conversions in all six directions (hostname and IP address).
2. Valid UDP conversions in all six directions.
3. Error handling: unknown unit, mixed categories, same unit, negative
   length/weight, below absolute zero, non-numeric/NaN/infinite values, missing
   arguments, unknown host.
4. Malformed raw requests sent with `nc` (garbage, binary data, oversized line,
   several requests on one TCP connection, bad UDP id) — server keeps running.
5. 10 TCP and 10 UDP clients started simultaneously (persistence + concurrency).
6. UDP reliability: 50% simulated loss with successful retransmission, and the
   give-up path when no server is running.
7. The server logs for the entire run.

---

## 5. Known bugs and limitations
* Results are rounded to 2 decimal places, so very small values may print as `0`
  (e.g. `0.001 km is 0 mi`), and converting a rounded result back may differ in the
  last digit.
* Only the six required conversions are supported; converting a unit to itself is
  reported as error 403 rather than echoing the value.
* The servers listen on IPv4 (`AF_INET`) only. Both clients therefore prefer the
  IPv4 address of a hostname (important on macOS, where `localhost` resolves to
  IPv6 `::1` first). A server reachable only over IPv6 is not supported.
* The UDP server has no duplicate suppression; this is intentional because requests
  are idempotent.
* The UDP client waits up to ~15 s before reporting that the server is unreachable.
* The TCP server uses one thread per connection; it is meant for classroom-scale
  load, not thousands of simultaneous clients (idle connections are dropped after
  10 s).
* `--drop` is a testing aid only; leave it off for normal use.
* `run_samples.sh` needs `nc` (netcat) for the raw-request tests.
