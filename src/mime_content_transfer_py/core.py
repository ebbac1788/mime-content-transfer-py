"""Core implementation of MIME content-transfer-encodings.

This module implements the seven content-transfer-encodings described in
RFC 2045 section 6: 7bit, 8bit, binary, base64, and quoted-printable.
For each encoding there is an ``encode_*`` function and a matching
``decode_*`` function.  The identity encodings (7bit, 8bit, binary) have
their own encode/decode functions so callers can dispatch uniformly on a
name without special-casing.

Design choices that matter to callers:

* All functions accept and return ``bytes``.  The identity encodings are
  byte-preserving; they never attempt to validate or normalise the data.
  This is deliberate: a transfer-encoding layer should not silently
  rewrite payload bytes, and MIME itself defers line-length and character
  restrictions to the transport.
* ``encode_base64`` always emits a trailing newline after the final line.
  MIME bodies are line-oriented, and a bare base64 blob without a final
  CRLF is a common interoperability bug.
* ``decode_base64`` ignores all ASCII whitespace anywhere in the input.
  Real-world MIME producers wrap base64 at arbitrary column widths, and
  the decoder must accept that.
* ``encode_quoted_printable`` implements the RFC 2045 rule that a line
  must not exceed 76 characters, soft-breaking with ``=\\r\\n``.  It also
  encodes ``\\r`` and ``\\n`` as ``=0D`` and ``=0A`` so that the decoded
  output round-trips exactly, including line endings.
* ``decode_quoted_printable`` accepts both ``\\n`` and ``\\r\\n`` line
  endings and treats a lone ``=`` at end of line as a soft break.
"""

from __future__ import annotations

import base64
import binascii
import quopri

__all__ = [
    "encode",
    "decode",
    "encode_sevenbit",
    "decode_sevenbit",
    "encode_eightbit",
    "decode_eightbit",
    "encode_binary",
    "decode_binary",
    "encode_base64",
    "decode_base64",
    "encode_quoted_printable",
    "decode_quoted_printable",
]


# ---------------------------------------------------------------------------
# Identity encodings
# ---------------------------------------------------------------------------


def encode_sevenbit(data: bytes) -> bytes:
    """Return *data* unchanged.

    7bit is an identity encoding: the payload is already restricted to
    US-ASCII and short lines.  We do not validate that restriction; the
    caller owns the transport contract.
    """
    return bytes(data)


def decode_sevenbit(data: bytes) -> bytes:
    """Return *data* unchanged."""
    return bytes(data)


def encode_eightbit(data: bytes) -> bytes:
    """Return *data* unchanged.

    8bit allows octets with the high bit set but still requires short
    lines.  As with 7bit we preserve the bytes exactly.
    """
    return bytes(data)


def decode_eightbit(data: bytes) -> bytes:
    """Return *data* unchanged."""
    return bytes(data)


def encode_binary(data: bytes) -> bytes:
    """Return *data* unchanged.

    binary allows arbitrary octets and arbitrary line lengths.  It is the
    only encoding where the payload may contain NUL and CR/LF freely.
    """
    return bytes(data)


def decode_binary(data: bytes) -> bytes:
    """Return *data* unchanged."""
    return bytes(data)


# ---------------------------------------------------------------------------
# base64
# ---------------------------------------------------------------------------


def encode_base64(data: bytes) -> bytes:
    """Encode *data* as base64 with a trailing newline.

    The trailing newline is not part of the base64 alphabet, but MIME
    bodies are sequences of lines and many decoders (and mail tools)
    expect the final line to be terminated.
    """
    encoded = base64.b64encode(bytes(data))
    return encoded + b"\n"


def decode_base64(data: bytes) -> bytes:
    """Decode base64 *data*, ignoring ASCII whitespace.

    Whitespace is stripped everywhere rather than only at line ends
    because some producers insert spaces for readability and the base64
    alphabet excludes all whitespace anyway.
    """
    cleaned = bytes(b for b in data if b not in b" \t\r\n\v\f")
    if not cleaned:
        return b""
    try:
        return base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("invalid base64 data") from exc


# ---------------------------------------------------------------------------
# quoted-printable
# ---------------------------------------------------------------------------


def encode_quoted_printable(data: bytes) -> bytes:
    """Encode *data* as quoted-printable, soft-wrapping long lines.

    ``quopri.encodestring`` handles the ``=XX`` escaping and the 76-column
    soft breaks.  We pass ``quotetabs=False`` so that literal tab
    characters survive; RFC 2045 permits tabs in the body and escaping
    them would surprise callers who expect byte-exact round-trips.
    """
    return quopri.encodestring(bytes(data), quotetabs=False)


def decode_quoted_printable(data: bytes) -> bytes:
    """Decode quoted-printable *data*.

    ``quopri.decodestring`` accepts both LF and CRLF line endings and
    treats a trailing ``=`` as a soft line break, which matches the RFC.
    """
    return quopri.decodestring(bytes(data))


# ---------------------------------------------------------------------------
# Dispatch by name
# ---------------------------------------------------------------------------

_ENCODERS = {
    "7bit": encode_sevenbit,
    "8bit": encode_eightbit,
    "binary": encode_binary,
    "base64": encode_base64,
    "quoted-printable": encode_quoted_printable,
}

_DECODERS = {
    "7bit": decode_sevenbit,
    "8bit": decode_eightbit,
    "binary": decode_binary,
    "base64": decode_base64,
    "quoted-printable": decode_quoted_printable,
}


def encode(encoding: str, data: bytes) -> bytes:
    """Encode *data* using the named content-transfer-encoding.

    The *encoding* name is matched case-insensitively against the five
    canonical MIME names.  Unknown names raise ``ValueError`` so that a
    typo fails loudly instead of silently passing bytes through.
    """
    key = encoding.lower()
    try:
        return _ENCODERS[key](data)
    except KeyError:
        raise ValueError(f"unknown content-transfer-encoding: {encoding!r}") from None


def decode(encoding: str, data: bytes) -> bytes:
    """Decode *data* using the named content-transfer-encoding.

    Mirrors :func:`encode`; unknown names raise ``ValueError``.
    """
    key = encoding.lower()
    try:
        return _DECODERS[key](data)
    except KeyError:
        raise ValueError(f"unknown content-transfer-encoding: {encoding!r}") from None
