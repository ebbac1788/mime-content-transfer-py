# mime-content-transfer-py

Encode and decode the five MIME content-transfer-encodings (7bit, 8bit,
binary, base64, quoted-printable) with a single uniform API over `bytes`.

```python
from mime_content_transfer_py import encode, decode

wire = encode("base64", b"hello, world")
# b'aGVsbG8sIHdvcmxk\n'

plain = decode("base64", wire)
# b'hello, world'

# The identity encodings are available directly too:
from mime_content_transfer_py import encode_quoted_printable, decode_quoted_printable

decode_quoted_printable(encode_quoted_printable(b"a=b"))  # b'a=b'
```

## Why this exists

MIME content-transfer-encodings are small, but they are easy to get
subtly wrong: base64 bodies are wrapped at arbitrary column widths,
quoted-printable soft breaks come with either LF or CRLF, and the
identity encodings still need named entry points so a caller can
dispatch on the `Content-Transfer-Encoding` header without a chain of
`if` statements.  This library puts all seven encodings (five distinct
encodings, plus the inverse direction of each) behind one `bytes`-in,
`bytes`-out surface.

The trade-off is that the identity encodings (7bit, 8bit, binary) do not
validate their input.  A transfer-encoding layer should not silently
rewrite payload bytes, and MIME itself defers line-length and character
restrictions to the transport, so `encode_sevenbit` returns exactly what
it was given.  If you need validation, check the payload before calling.

## The awkward edge

`encode_base64` appends a trailing newline to its output, because MIME
bodies are line-oriented and a base64 blob without a final CRLF is a
common interoperability bug.  If you are comparing against a base64
implementation that does not add one, strip it first.  Conversely,
`decode_base64` ignores all ASCII whitespace anywhere in the input, so
it accepts wrapped, spaced, or otherwise decorated base64.

## API

All functions take and return `bytes`.

- `encode(encoding, data)` / `decode(encoding, data)` — dispatch on a
  case-insensitive encoding name: `"7bit"`, `"8bit"`, `"binary"`,
  `"base64"`, `"quoted-printable"`.  Unknown names raise `ValueError`.
- `encode_sevenbit` / `decode_sevenbit`
- `encode_eightbit` / `decode_eightbit`
- `encode_binary` / `decode_binary`
- `encode_base64` / `decode_base64`
- `encode_quoted_printable` / `decode_quoted_printable`
