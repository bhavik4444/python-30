# Lecture 6: Text and regular expressions

> Unit 2 · about 1.75 hours · Builds on: Lectures 3-5 · Used in: Lectures 15, 17, 19, 22, 25 (the tokenizer thread)

## Why this matters

Text is data too: logs, CSV fields, user input, and the training data of every language model. Before a model like GPT sees any text, a **tokenizer** cuts it into pieces, and the first step of GPT-2's tokenizer is a single regular expression. This lecture teaches you to process text with string methods when they're enough and with regular expressions when you need patterns, and the problem set has you build that first tokenizer step yourself.

## Today

| Part | Time |
|---|---|
| 1: String methods first | 5 min |
| 2-5: Regex syntax, matching, groups | 20 min |
| 6-8: findall, sub, compile, pitfalls | 15 min |
| 9-10: Text vs bytes, from words to tokens | 10 min |
| Problem set | 50 min |

## 1. Try string methods first

Many text tasks don't need regex at all:

| Task | String method |
|---|---|
| Starts or ends with | `s.startswith("http")`, `s.endswith(".csv")` |
| Split on a fixed separator | `s.split(",")`, `s.partition("=")` |
| Replace fixed text | `s.replace("\t", " ")` |
| Case-insensitive compare | `a.casefold() == b.casefold()` |
| Character tests | `s.isdigit()`, `s.isalpha()`, `s.isspace()` |

`partition` splits at the first separator and always returns three parts, which makes it great for `key=value` lines:

```pycon
>>> "lr=0.001".partition("=")
('lr', '=', '0.001')
```

Reach for regex when the text has a **shape** rather than fixed characters: "four digits, a dash, two digits", "an `@` with word characters on both sides".

## 2. Raw strings

Regex patterns use backslashes a lot (`\d`, `\s`). In normal strings, Python itself interprets some backslash sequences: `"\b"` is a backspace character. A **raw string**, `r"..."`, keeps every backslash exactly as typed, so the regex engine receives what you wrote. Always write patterns as raw strings.

```pycon
>>> len("\b"), len(r"\b")
(1, 2)
```

## 3. The pattern language

| Pattern | Matches |
|---|---|
| `.` | any character except a newline |
| `\d` `\w` `\s` | a digit, a word character (letter, digit, `_`), a whitespace character |
| `\D` `\W` `\S` | anything that is *not* a digit / word character / whitespace |
| `[abc]` `[a-z]` | one character from the set or range |
| `[^abc]` | one character *not* in the set |
| `^` `$` | start and end of the string |
| `\b` | a word boundary (between a `\w` and a non-`\w`) |
| `*` `+` `?` | 0 or more, 1 or more, 0 or 1 of the previous item |
| `{3}` `{2,5}` | exactly 3, between 2 and 5 |
| `a\|b` | `a` or `b` |
| `( )` | a capturing group |
| `(?: )` | a group that doesn't capture (just for grouping) |
| `(?P<name> )` | a named capturing group |
| `\.` `\(` `\\` | a literal `.`, `(`, `\` |

## 4. search, match, fullmatch

```pycon
>>> import re
>>> m = re.search(r"\d+", "batch 32 of 100")
>>> m.group(), m.span()
('32', (6, 8))
>>> re.match(r"\d+", "batch 32") is None
True
>>> re.fullmatch(r"\d{4}-\d{2}-\d{2}", "2026-12-11") is not None
True
```

| Function | Looks for the pattern |
|---|---|
| `re.search` | anywhere in the string (the first match) |
| `re.match` | only at the very start |
| `re.fullmatch` | the whole string must match (use this for validation) |

They return a **match object**, or `None` if nothing matched. Always handle the `None` case before calling `.group()`, or you'll get `AttributeError: 'NoneType' object has no attribute 'group'`.

## 5. Groups pull out the parts

Parentheses capture parts of the match. Named groups make the code self-explanatory:

```pycon
>>> pattern = r"(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})"
>>> m = re.search(pattern, "released on 2026-12-11")
>>> m["year"], m.groupdict()
('2026', {'year': '2026', 'month': '12', 'day': '11'})
```

`m.group(1)` gets the first group by number; `m["year"]` gets it by name. Prefer names once there are more than two groups.

### Greedy vs lazy

`*` and `+` are **greedy**: they take as much as they can. Adding `?` makes them **lazy**: as little as possible.

```pycon
>>> re.findall(r"<.+>", "<b>bold</b>")
['<b>bold</b>']
>>> re.findall(r"<.+?>", "<b>bold</b>")
['<b>', '</b>']
```

### Word boundaries

```pycon
>>> re.findall(r"\bcat\b", "cat concatenate cat.")
['cat', 'cat']
```

Without `\b`, the `cat` inside "concatenate" would match too.

## 6. findall, finditer, split

```pycon
>>> re.findall(r"\d+", "3 cats, 12 dogs")
['3', '12']
>>> re.findall(r"(\w+)=(\d+)", "lr=3 epochs=10")
[('lr', '3'), ('epochs', '10')]
>>> [m.start() for m in re.finditer(r"a", "banana")]
[1, 3, 5]
>>> re.split(r"[,;]\s*", "a, b;c ,d")
['a', 'b', 'c ', 'd']
```

Watch the second line: when the pattern has groups, `findall` returns the **groups** (tuples if there are several), not the whole match. When you need positions or the full match together with groups, use `finditer`, which yields match objects one at a time.

## 7. Substitution

```pycon
>>> re.sub(r"\s+", " ", "too    many   spaces")
'too many spaces'
>>> re.sub(r"(\d{4})-(\d{2})-(\d{2})", r"\3/\2/\1", "2026-12-11")
'11/12/2026'
>>> re.sub(r"\d+", lambda m: str(int(m.group()) * 2), "3 apples, 10 pears")
'6 apples, 20 pears'
```

- `\1`, `\2` in the replacement refer to groups (use `\g<name>` for named groups).
- The replacement can be a **function** that receives each match object and returns the replacement text. `lambda m: ...` is a one-line function; Lecture 16 covers lambdas. This is how you do replacements that need logic, such as masking all but the last four digits.

## 8. Compiling and readable patterns

`re.compile` turns a pattern into a reusable object. Python caches recently used patterns anyway, so compiling is mainly about **readability**: you give the pattern a name and define it once. `re.VERBOSE` lets you spread a pattern over several lines with comments (whitespace inside the pattern is ignored):

```python
import re

DATE = re.compile(
    r"""
    (?P<day>\d{1,2})      # day, one or two digits
    \s+
    (?P<month>[a-z]{3})   # three-letter month
    \s+
    (?P<year>\d{4})
    """,
    re.VERBOSE | re.IGNORECASE,
)
```

```pycon
>>> DATE.search("Released on 14 Mar 2026").groupdict()
{'day': '14', 'month': 'Mar', 'year': '2026'}
```

### Pitfalls

- **Don't parse HTML, JSON or CSV with regex.** Use a parser (`json`, `csv`, an HTML library). Their edge cases (escaping, nesting, quoting) defeat regex.
- **Nested quantifiers like `(a+)+` can freeze your program** on certain inputs, because the engine tries an exponential number of ways to match. Keep patterns simple and specific.
- **Write tests for every pattern.** A regex that looks right often matches too much or too little.

## 9. Text vs bytes

A `str` is a sequence of Unicode **characters**. Files, network messages and many tokenizers work with **bytes**, numbers from 0 to 255. **Encoding** turns text into bytes and **decoding** turns bytes back into text. UTF-8, the standard encoding (and the one you've been passing to `open`), uses 1 byte for each ASCII character and 2 to 4 bytes for everything else:

```pycon
>>> s = "naïve café 🙂"
>>> len(s)
12
>>> b = s.encode("utf-8")
>>> len(b)
17
>>> b[:6]
b'na\xc3\xafve'
>>> b.decode("utf-8") == s
True
>>> list("é".encode("utf-8"))
[195, 169]
```

`b'...'` is a `bytes` literal. Python shows printable ASCII bytes as characters and every other byte as `\x` plus two hex digits, so `ï` appears as the two bytes `\xc3\xaf`. Opening a file in `"rb"` mode gives you bytes like these.

Because one character can take several bytes, cutting a byte string at an arbitrary position can split a character in half, and decoding then fails:

```pycon
>>> "é".encode("utf-8")[:1].decode("utf-8")
Traceback (most recent call last):
  ...
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc3 in position 0: unexpected end of data
```

**Why tokenizers care:** GPT-2 and many later models tokenize UTF-8 **bytes**, not characters. There are only 256 possible bytes, so any text in any language, emoji included, can be represented and nothing is ever "unknown" to the model. The price is that a model's tokens don't always line up with whole characters.

## 10. From words to tokens

A naive tokenizer:

```pycon
>>> re.findall(r"\w+|[^\w\s]", "Hello, world! It's 2026.")
['Hello', ',', 'world', '!', 'It', "'", 's', '2026', '.']
```

This throws away the spaces, so you can't rebuild the original text. GPT-2's pre-tokenizer keeps every character: a single space stays attached to the word after it (`" world"`), contractions like `'s` and `'t` become their own tokens, and runs of letters, digits and punctuation are separated. Joining the tokens gives back the exact original text. In the problem set you'll write this pre-tokenizer yourself.

## Cheat sheet

| Task | Code |
|---|---|
| Validate a whole string | `re.fullmatch(r"...", s)` |
| First match anywhere | `m = re.search(r"...", s)`, then `if m:` |
| All matches as strings | `re.findall(r"...", s)` |
| All matches with positions | `for m in re.finditer(r"...", s):` |
| Named group | `(?P<name>...)`, then `m["name"]` |
| Replace | `re.sub(r"...", "new", s)` |
| Replace with logic | `re.sub(r"...", func, s)` |
| Readable, reusable pattern | `re.compile(r"""...""", re.VERBOSE)` |
| Text to bytes and back | `s.encode("utf-8")`, `b.decode("utf-8")` |

## Common mistakes

- Forgetting the `r` prefix.
- Using `re.match` when you meant `re.search`.
- Calling `.group()` on `None`.
- Expecting `findall` to return whole matches when the pattern has groups.
- Unescaped `.` meaning "any character" in patterns like `r"3.14"`.

## Check yourself

1. What's the difference between `re.search(r"\d+", s)` and `re.fullmatch(r"\d+", s)` for `s = "abc123"`?
2. Why does `re.findall(r"(\d+)-(\d+)", "1-2 3-4")` return tuples?
3. Write a pattern that matches `"3.14"` but not `"3x14"`.
4. Why is `len("€")` equal to 1 while `len("€".encode("utf-8"))` is 3?

<details>
<summary>Answers</summary>

1. `search` finds `"123"`. `fullmatch` returns `None` because the whole string isn't digits.
2. The pattern has two groups, so each match is reported as a tuple of the two captured strings: `[('1', '2'), ('3', '4')]`.
3. `r"3\.14"`. The backslash makes the dot a literal dot.
4. `len` of a `str` counts characters; `len` of `bytes` counts bytes. UTF-8 needs three bytes for `€` because it's outside ASCII.

</details>

## Problem set 6

Work in `psets/pset06/`. Every problem comes with tests you write in `test_text.py`.

### Problem 1: a GPT-style pre-tokenizer (`tokenize_text.py`)

```py
def pretokenize(text: str) -> list[str]: ...
```

**Specification**

1. The contractions `'s`, `'t`, `'re`, `'ve`, `'m`, `'ll`, `'d` are separate tokens: `"don't"` gives `["don", "'t"]`.
2. A run of letters is a token, a run of digits is a token, and a run of other non-space characters (punctuation and symbols) is a token.
3. A **single space** directly before a letter, digit or punctuation run belongs to that token: `"hello world"` gives `["hello", " world"]`.
4. Any other whitespace forms its own token. If several whitespace characters come before a word, all of them except the last become one token; the last one then attaches to the word if it's a space (rule 3), and otherwise becomes a token of its own.
5. **Nothing is lost:** `"".join(pretokenize(text)) == text` for every string.

Use a single compiled regex with `findall`. Letters can be ASCII `[A-Za-z]` for this problem.

| Input | Output |
|---|---|
| `"Hello world"` | `["Hello", " world"]` |
| `"I don't know!"` | `["I", " don", "'t", " know", "!"]` |
| `"GPT-4 has 1.8T params"` | `["GPT", "-", "4", " has", " 1", ".", "8", "T", " params"]` |
| `"a  b"` | `["a", " ", " b"]` |
| `"hi  "` | `["hi", "  "]` |
| `"line1\nline2"` | `["line", "1", "\n", "line", "2"]` |
| `"a\n\nb"` | `["a", "\n", "\n", "b"]` |
| `"they're here"` | `["they", "'re", " here"]` |

**Hints**

- Order the alternatives in your pattern carefully. The regex engine tries them left to right at each position, and the first one that matches wins.
- Rule 4 needs a **lookahead**: `(?!\S)` means "not followed by a non-space character", without consuming anything. Think about what `\s+(?!\S)` does at the end of `"a  b"`'s two spaces.
- Test rule 5 with a parametrized test over ten different strings, including empty, all spaces, and punctuation-only.

**Going further:** GPT-2 uses Unicode letter classes instead of `[A-Za-z]`, which Python's built-in `re` doesn't support. Read about the third-party `regex` module and `\p{L}`, and try `"naïve café"` with both versions.

### Problem 2: log analyzer (`logs.py`)

Web servers write one line per request. Save this as `psets/pset06/access.log`:

```text
192.168.1.10 - - [11/Dec/2026:10:15:32 +0000] "GET /index.html HTTP/1.1" 200 5120
192.168.1.11 - - [11/Dec/2026:10:15:40 +0000] "GET /about.html HTTP/1.1" 200 2048
10.0.0.5 - - [11/Dec/2026:10:16:01 +0000] "POST /api/login HTTP/1.1" 401 128
192.168.1.10 - - [11/Dec/2026:10:16:05 +0000] "GET /index.html HTTP/1.1" 304 -
10.0.0.7 - - [11/Dec/2026:10:17:12 +0000] "GET /missing HTTP/1.1" 404 512
this line is corrupted
192.168.1.12 - - [11/Dec/2026:10:18:30 +0000] "GET /index.html HTTP/1.1" 200 5120
10.0.0.5 - - [11/Dec/2026:10:19:00 +0000] "POST /api/login HTTP/1.1" 500 0
```

```py
def parse_line(line: str) -> dict | None: ...
def summarize(lines: list[str]) -> dict: ...
```

- `parse_line` uses one compiled pattern with named groups and returns `{"ip", "time", "method", "path", "status", "size"}`. `status` and `size` are ints, and a size of `-` becomes `0`. A line that doesn't match returns `None`.
- `summarize` returns a dict with: `requests` (valid lines), `malformed` (invalid lines), `status_counts` (a dict like `{200: 3, 304: 1, ...}`), `top_paths` (the three most requested paths with their counts, most requested first, ties broken alphabetically), `bytes_sent` (total), and `error_rate` (the fraction of valid requests with status 400 or above, rounded to three decimals).
- `main()` reads the file given on the command line and prints the summary as indented JSON.

For the sample file: 7 valid requests, 1 malformed, `bytes_sent` is 12928, `error_rate` is 0.429, and `top_paths` starts with `["/index.html", 3]`.

Use a plain dict with `.get(key, 0) + 1` for counting. Lecture 15 introduces `Counter`, which does this for you.

### Problem 3: redactor (`redact.py`)

```py
def redact(text: str) -> str: ...
```

- Email addresses become `[EMAIL]`.
- Phone numbers become `[PHONE]`: ten digits, written together (`5551234567`) or in groups of 3, 3 and 4 separated by spaces or dashes (`555 123 4567`, `555-123-4567`), optionally preceded by a country code: a `+`, one to three digits, and a space (`+1 555-123-4567`).
- A 16-digit card number written in four groups (separated by spaces or dashes, or not at all) keeps only its last four digits: `"4111 1111 1111 1234"` becomes `"**** **** **** 1234"`. Use `re.sub` with a function, and keep the original separators.

| Input | Output |
|---|---|
| `"mail me at ada.l@uni.edu"` | `"mail me at [EMAIL]"` |
| `"call +1 555-123-4567 now"` | `"call [PHONE] now"` |
| `"or 5551234567"` | `"or [PHONE]"` |
| `"card 4111-1111-1111-1234"` | `"card ****-****-****-1234"` |
| `"order 12345"` | `"order 12345"` (unchanged) |

Write at least two tests per rule, including one text that should stay unchanged.

**Hint:** a 16-digit card number written without separators contains ten-digit stretches that look like phone numbers. Use `\b` so patterns can't match inside a longer number, and think about which substitution should run first.

### Submit

```bash
$ uv run pytest psets/pset06 -v
$ git add psets/pset06
$ git commit -m "Solve pset 6: pre-tokenizer, log analyzer, redactor"
```

Done when:

- [ ] Every row in every table passes as a test
- [ ] `pretokenize` round-trips every string you test
- [ ] Each pattern is compiled once, at module level, with a descriptive name
