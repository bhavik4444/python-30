# Lecture 25: Command-line tools, config and HTTP

> Unit 6 · about 1.75 hours · Builds on: Lectures 4, 5, 18, 21, 22, 23 · Used in: every tool and service you'll build, including calling LLM APIs

## Why this matters

Most useful Python programs are tools someone runs from a terminal: training scripts with a dozen options, data-processing jobs, evaluation runners. They need a proper command-line interface, settings that can change without editing code, secrets that never end up in Git, and often data from a web API. Calling an LLM provider's API is exactly this pattern: an HTTP request with a JSON body and an API key read from an environment variable. This lecture finishes Unit 6 by giving `python_30` a real command-line tool that talks to the GitHub API.

## Today

| Part | Time |
|---|---|
| 1-2: CLI design and `argparse` | 15 min |
| 3: Configuration and environment variables | 5 min |
| 4: Secrets | 5 min |
| 5-6: HTTP and `httpx` | 10 min |
| 7: Testing HTTP code without the network | 10 min |
| 8: Many requests at once: threads | 10 min |
| Problem set | 45 min |

## 1. What makes a good command-line tool

- **Arguments** for the main inputs (`python-30 tokens book.txt`), **options** for adjustments (`--top 20`), **flags** for on/off switches (`--json`).
- **Subcommands** when a tool does several things, like `git commit` and `git push`.
- `--help` that explains everything, generated from the same code that parses the arguments.
- **Exit codes:** 0 for success, 1 for errors, 2 for usage mistakes (Lecture 4).
- **stdout for results, stderr for messages**, so results can be piped into other programs (`python-30 tokens book.txt --json > stats.json`) while errors still reach the screen.

## 2. `argparse`

```python
import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="greet", description="Greet people.")
    parser.add_argument("names", nargs="+", help="who to greet")
    parser.add_argument("--times", type=int, default=1, help="repeat count (default: 1)")
    parser.add_argument("--shout", action="store_true", help="use capital letters")
    parser.add_argument("--style", choices=["plain", "fancy"], default="plain")
    return parser
```

```pycon
>>> args = build_parser().parse_args(["ada", "alan", "--times", "2", "--shout"])
>>> args
Namespace(names=['ada', 'alan'], times=2, shout=True, style='plain')
>>> build_parser().parse_args(["ada", "--times", "two"])
Traceback (most recent call last):
  ...
SystemExit: 2
```

- An argument without `--` is **positional**; `nargs="+"` means one or more values, collected into a list.
- `type=int` converts the string and rejects bad input; `choices` limits the allowed values; `action="store_true"` makes a flag that is `False` unless given.
- On bad input, `argparse` prints a usage message to stderr and exits with code 2 by raising `SystemExit`.
- `parse_args(list_of_strings)` parses a list you provide instead of `sys.argv`. That's what makes CLIs **testable**.

### Subcommands and the `main(argv)` pattern

```python
def cmd_add(args: argparse.Namespace) -> int:
    print(args.a + args.b)
    return 0


def cmd_mul(args: argparse.Namespace) -> int:
    print(args.a * args.b)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="calc")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, func in [("add", cmd_add), ("mul", cmd_mul)]:
        p = sub.add_parser(name, help=f"{name} two numbers")
        p.add_argument("a", type=float)
        p.add_argument("b", type=float)
        p.set_defaults(func=func)
    args = parser.parse_args(argv)
    return args.func(args)
```

```pycon
>>> main(["add", "2", "3"])
5.0
0
>>> main(["mul", "2", "3"])
6.0
0
```

- Each subcommand gets its own parser and its own arguments.
- `set_defaults(func=...)` stores which function handles the subcommand, so `main` dispatches with one line.
- `main(argv=None)` parses `sys.argv` when called with nothing (from the terminal) and a list when called from a test. It **returns** an exit code instead of calling `sys.exit`, so tests can check it.
- A console script entry point (`python-30 = "python_30.cli:main"`) calls `sys.exit(main())` for you, so the returned int becomes the process's exit code.

Two popular alternatives build CLIs from decorated functions and type hints: `click` and `typer`. Learn `argparse` first; it's in the standard library and everything else builds on the same ideas.

## 3. Configuration and environment variables

Settings come from several places. The usual **precedence**, from strongest to weakest:

1. command-line options
2. environment variables
3. a config file (JSON or TOML)
4. defaults in the code

Environment variables are key-value strings that a process inherits from the shell that started it:

```pycon
>>> import os
>>> os.environ["PY30_EPOCHS"] = "20"
>>> int(os.getenv("PY30_EPOCHS", "10")), os.getenv("PY30_MISSING", "default")
(20, 'default')
```

- `os.environ` behaves like a dict; `os.getenv(name, default)` returns the default if the variable isn't set.
- Values are **always strings**; convert and validate them like command-line input.
- In the shell: `export GITHUB_TOKEN=...`, or for one command only: `GITHUB_TOKEN=... uv run python-30 repo numpy/numpy`.

A `.env` file keeps per-project variables in one place during development. `python-dotenv` (`uv add python-dotenv`) loads it into `os.environ`:

```py
from dotenv import load_dotenv

load_dotenv()   # finds .env by searching upwards from this file's folder; variables already set win
token = os.getenv("GITHUB_TOKEN")
```

Your `.gitignore` already contains `.env` (Lecture 2). Commit a `.env.example` with the variable **names** and fake values, so others know what to set.

## 4. Secrets

- **Never** put API keys, passwords or tokens in code or in Git. Read them from the environment.
- If a secret is ever committed, deleting it in a later commit is **not enough**: it's still in the history (Lecture 2). Revoke the key immediately and create a new one. GitHub scans public repositories for leaked keys, and so do attackers, within minutes.
- In CI, store secrets in the repository's **Settings → Secrets and variables → Actions** and pass them to steps as environment variables.
- Don't log secrets, and hide them from reprs (`field(repr=False)` in a dataclass, Lecture 20).

## 5. HTTP in five minutes

A web API is a program you talk to with **HTTP requests**:

| Part | Examples |
|---|---|
| **Method** | `GET` (read), `POST` (create or send data), `PUT`/`PATCH` (update), `DELETE` |
| **URL** | `https://api.github.com/repos/numpy/numpy`, plus query parameters like `?per_page=5` |
| **Headers** | metadata: `Authorization: Bearer <token>`, `Accept: application/json` |
| **Body** | data you send, usually JSON (for `POST`) |

The **response** has a status code, headers and a body:

| Status | Meaning | What your code should do |
|---|---|---|
| 2xx | success | use the body |
| 4xx | **your** request was wrong (404 not found, 401/403 not allowed, 429 too many requests) | report it clearly; don't retry, except 429 after waiting |
| 5xx | the **server** had a problem | retry a few times with a delay |

## 6. `httpx`

```bash
$ uv add httpx
```

```py
import os

import httpx

headers = {"Accept": "application/vnd.github+json"}
token = os.getenv("GITHUB_TOKEN")
if token:
    headers["Authorization"] = f"Bearer {token}"

response = httpx.get("https://api.github.com/repos/numpy/numpy", headers=headers, timeout=10.0)
response.raise_for_status()   # raises httpx.HTTPStatusError for 4xx and 5xx
data = response.json()
print(data["stargazers_count"])
```

- **Always set a timeout.** Without one, a stuck server can hang your program forever. (`httpx` defaults to 5 seconds; the older `requests` library defaults to waiting forever.)
- `raise_for_status()` turns error responses into exceptions, so failures can't be mistaken for data.
- Network problems (no connection, DNS failure, timeout) raise `httpx.RequestError` subclasses; bad statuses raise `httpx.HTTPStatusError`. Catch them separately: they need different messages.
- For several requests, use a **client**, which reuses connections and holds shared settings: `with httpx.Client(base_url="https://api.github.com", headers=headers, timeout=10.0) as client: client.get("/repos/numpy/numpy")`.
- **Retry** only transient failures (network errors, 5xx, 429), only for requests that are safe to repeat (`GET`), and with a delay between attempts. Your `@retry` decorator from Lecture 18 does this.

An LLM API call has exactly the same shape: a `POST` with a JSON body describing the model and messages, an API key in a header read from an environment variable, a generous timeout, and `raise_for_status()`.

## 7. Testing HTTP code without the network

Tests must not call real APIs: they'd be slow, flaky, rate-limited and dependent on data that changes. `httpx` has a built-in fake network, `MockTransport`, which sends each request to a function you write:

```python
import httpx


def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/repos/python/cpython":
        return httpx.Response(200, json={"full_name": "python/cpython", "stargazers_count": 70000})
    return httpx.Response(404, json={"message": "Not Found"})


client = httpx.Client(base_url="https://api.github.com", transport=httpx.MockTransport(handler))
```

```pycon
>>> r = client.get("/repos/python/cpython")
>>> r.status_code, r.json()["stargazers_count"]
(200, 70000)
>>> client.get("/repos/nobody/nothing").raise_for_status()
Traceback (most recent call last):
  ...
httpx.HTTPStatusError: Client error '404 Not Found' for url 'https://api.github.com/repos/nobody/nothing'
...
```

The design lesson: **pass the client into your functions** instead of creating it inside them. Then production code passes a real client, and tests pass one with a `MockTransport`. The handler can also check what your code sent, such as whether the `Authorization` header is present.

## 8. Many requests at once: threads

Fetching ten repositories one after another spends almost all its time **waiting** for the network. Threads let those waits overlap. This example fakes a slow network with `MockTransport`, so you can run it offline:

```python
import time
from concurrent.futures import ThreadPoolExecutor

import httpx


def slow_handler(request: httpx.Request) -> httpx.Response:
    time.sleep(0.2)                             # pretend every request takes 0.2 s
    return httpx.Response(200, json={"path": request.url.path})


slow_client = httpx.Client(base_url="https://api.example.com", transport=httpx.MockTransport(slow_handler))
paths = [f"/items/{i}" for i in range(10)]


def get_json(path: str) -> dict:
    return slow_client.get(path).json()


start = time.perf_counter()
one_by_one = [get_json(p) for p in paths]
print(f"one by one: {time.perf_counter() - start:.1f} s")     # about 2.0 s

start = time.perf_counter()
with ThreadPoolExecutor(max_workers=10) as pool:
    together = list(pool.map(get_json, paths))
print(f"with threads: {time.perf_counter() - start:.1f} s")   # about 0.2 s

assert together == one_by_one                  # same results, in input order
```

`pool.map(func, items)` works like the built-in `map`, but runs the calls in up to `max_workers` threads and still returns the results in input order. The `with` block waits for every call to finish. If a call raises, the exception is raised again when you reach that result.

**Why not threads for everything?** In the standard CPython build, the **GIL** (global interpreter lock) lets only one thread run Python bytecode at a time. While a thread waits for the network or the disk it releases the GIL, so threads speed up **I/O-bound** work. They don't speed up **CPU-bound** pure-Python work, such as a loop over a million numbers. For that, `ProcessPoolExecutor` (same interface) runs separate Python processes, each with its own GIL, at the cost of copying data between them. NumPy releases the GIL inside its heavy C routines, which is one more reason vectorized code wins.

You'll also meet `asyncio`, a different model for handling thousands of connections in one thread, used by web servers and async API clients (`httpx.AsyncClient`). Learn it when you need it; for a command-line tool that makes a handful of requests, a thread pool is simpler.

## Cheat sheet

| Task | Code |
|---|---|
| Parser | `argparse.ArgumentParser(prog=..., description=...)` |
| Positional / option / flag | `add_argument("path")`, `add_argument("--top", type=int, default=10)`, `add_argument("--json", action="store_true")` |
| Subcommands | `sub = parser.add_subparsers(dest="command", required=True)` + `set_defaults(func=...)` |
| Testable entry point | `def main(argv: list[str] \| None = None) -> int` |
| Read a setting | `os.getenv("NAME", "default")` |
| Load `.env` | `from dotenv import load_dotenv; load_dotenv()` |
| GET with a timeout | `httpx.get(url, params=..., headers=..., timeout=10.0)` |
| Fail on error status | `response.raise_for_status()` |
| Fake network in tests | `httpx.Client(transport=httpx.MockTransport(handler))` |
| Run I/O-bound calls in parallel | `with ThreadPoolExecutor(max_workers=8) as pool: results = list(pool.map(f, items))` |

## Common mistakes

- Reading `sys.argv` by hand once a tool has more than one option.
- Calling `sys.exit` deep inside library functions instead of raising and letting `main` decide.
- HTTP requests without a timeout.
- Retrying 4xx errors (they'll fail the same way every time).
- Secrets in code, in Git history, or in logs.
- Tests that hit the real network.
- Using threads to speed up CPU-bound pure-Python code. The GIL lets only one thread run Python at a time; use processes or NumPy.

## Read real code

`python -m json.tool` is a small real command-line tool in the standard library, built with `argparse`. Read its source (`import json.tool, inspect; print(inspect.getsource(json.tool))`). Find how it handles reading from a file or from stdin, how it reports invalid JSON, and what exit code it uses for errors.

## Check yourself

1. Why should `main` take an optional `argv` parameter and return an int?
2. A request returns status 403 with the message "API rate limit exceeded". Should your code retry immediately? What should it tell the user?
3. Why pass an `httpx.Client` into `fetch_repo` instead of creating one inside it?
4. Ten threads fetch ten URLs in 0.2 s instead of 2 s. Why would ten threads not make a pure-Python prime counter ten times faster?

<details>
<summary>Answers</summary>

1. Tests can call `main([...])` with any arguments and check the returned exit code, without touching `sys.argv` or catching `SystemExit`.
2. No. Retrying immediately will fail again. Tell the user the limit was hit, when it resets if known, and that setting `GITHUB_TOKEN` raises the limit.
3. Tests can pass a client with a `MockTransport`, and production code can share one configured client (base URL, headers, timeout) across many calls.
4. Network waits release the GIL, so the ten waits overlap. Counting primes is Python bytecode running all the time, and the GIL lets only one thread do that at once, so the threads just take turns.

</details>

## Problem set 25: the `python-30` command-line tool

Build `src/python_30/cli.py` and `src/python_30/github.py`, and point the console script at the new CLI: in `pyproject.toml`, `python-30 = "python_30.cli:main"`. Run `uv sync` afterwards. Set up: `uv add httpx python-dotenv`.

### The commands

```text
$ uv run python-30 --version
python-30 0.1.0

$ uv run python-30 tokens psets/pset15/alice.txt --top 5
the        1642
,          1532
...

$ uv run python-30 tokens - --top 3 < some.txt        # "-" reads stdin

$ uv run python-30 repo numpy/numpy
numpy/numpy: 31,000 stars, 11,000 forks, language Python, license BSD-3-Clause

$ uv run python-30 repo numpy/numpy --json
{"full_name": "numpy/numpy", "stars": ..., ...}

$ uv run python-30 repo numpy/numpy pandas-dev/pandas python/cpython
numpy/numpy: ...
pandas-dev/pandas: ...
python/cpython: ...
```

(Your numbers will differ.)

**`tokens FILE`**: counts tokens with your `python_30.text` tokenizer. Options: `--top N` (default 10), `--min-count K` (default 1), `--json` (print a JSON object of token to count instead of the aligned table). `FILE` may be `-` for stdin. A missing file prints an error to stderr and returns exit code 1.

**`repo OWNER/NAME [OWNER/NAME ...]`**: shows the details of one or more repositories from the GitHub API, one line each, in the order given. Option: `--json` (one JSON object per repository, as a list). An argument without exactly one `/` is a usage error.

### `github.py`

```py
def fetch_repo(owner: str, name: str, *, client: httpx.Client) -> dict: ...
def fetch_many(full_names: list[str], *, client: httpx.Client, max_workers: int = 8) -> list[dict]: ...
def make_client(token: str | None = None) -> httpx.Client: ...
class RepoNotFoundError(Exception): ...
class RateLimitError(Exception): ...
```

- `fetch_repo` calls `GET /repos/{owner}/{name}` and returns a dict with `full_name`, `stars`, `forks`, `open_issues`, `language`, `license` (the license's `spdx_id`, or `None`) and `pushed_at`. Map 404 to `RepoNotFoundError` and a 403 or 429 rate-limit response to `RateLimitError`, both raised **from** the `httpx` error (Lecture 21). Use your `@retry` from `python_30.utils` for network errors and 5xx responses only.
- `make_client` builds a client with `base_url="https://api.github.com"`, the `Accept: application/vnd.github+json` header, a 10-second timeout, and `Authorization: Bearer <token>` only if a token is given.
- `fetch_many` takes names like `"numpy/numpy"` and fetches them concurrently with a `ThreadPoolExecutor`, returning the results in the input order.
- In `cli.py`, the `repo` command calls `load_dotenv()`, reads `GITHUB_TOKEN` from the environment (it's optional: without it, GitHub allows 60 requests per hour), and turns each exception into a clear one-line message with exit code 1.

### Tests (`tests/test_cli.py` and `tests/test_github.py`)

No test may use the real network.

- CLI: call `main([...])` and check the return code and output with `capsys`: `--version`, `tokens` on a file in `tmp_path`, `tokens -` by monkeypatching `sys.stdin` with `io.StringIO(...)`, a missing file (exit code 1), and a bad `repo` argument (`SystemExit` with code 2).
- `fetch_repo` with a `MockTransport`: the success case maps fields correctly; 404 raises `RepoNotFoundError`; a rate-limit response raises `RateLimitError`; a 500 followed by a 200 succeeds thanks to `retry` (count requests in the handler, and monkeypatch `time.sleep`).
- `make_client(token="abc")` sends `Authorization: Bearer abc` (assert inside the handler), and `make_client()` sends no `Authorization` header.
- `fetch_many` with a handler that sleeps 0.1 s per request: ten names finish in well under half a second, and the results come back in input order.
- The `repo` command end to end: monkeypatch `python_30.github.make_client` (where `cli.py` looks it up) to return a mock client.

### Going further: a cache

Add `cached_fetch_repo(owner, name, *, client, cache_dir, ttl_seconds=3600)`, which stores results as JSON in `cache_dir / f"{owner}__{name}.json"` together with the time they were fetched, and returns a cached entry younger than `ttl_seconds` without any request. Use `.cache/github` as the folder, add `.cache/` to `.gitignore`, and give `repo` a `--no-cache` flag. Test it by monkeypatching `time.time`: a second call within the TTL makes no request; after the TTL it fetches again.

### Try it for real

Run `uv run python-30 repo` on three repositories you use. Create a GitHub token (Settings → Developer settings → Personal access tokens, fine-grained, read-only public access), put it in `.env`, and confirm `git status` doesn't show `.env`. Commit a `.env.example` containing `GITHUB_TOKEN=your-token-here`.

### Read real code

Do the `json.tool` reading and answer in `NOTES.md`.

### Submit

Through a pull request, with CI green (Lecture 24).

Done when:

- [ ] `uv run python-30 --help` documents every command and option
- [ ] All tests pass with no network access
- [ ] Errors produce one-line messages and the right exit codes
- [ ] No token appears anywhere in the repository or its history
