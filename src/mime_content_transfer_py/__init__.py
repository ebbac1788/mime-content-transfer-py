"""MIME Content Transfer library.

Exports the public API for encoding and decoding all seven MIME
content-transfer-encodings: 7bit, 8bit, binary, base64, quoted-printable,
and their inverses (the inverse of an identity encoding is itself).
"""

from .core import (
    decode,
    decode_base64,
    decode_binary,
    decode_eightbit,
    decode_quoted_printable,
    decode_sevenbit,
    encode,
    encode_base64,
    encode_binary,
    encode_eightbit,
    encode_quoted_printable,
    encode_sevenbit,
)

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
