"""Tests for mime_content_transfer_py.core.

These exercise the documented behaviour of each encoding, the round-trips
that the implementation actually guarantees, and the error paths that the
code explicitly handles.  Nothing here asserts behaviour the library does
not claim.
"""

import unittest

from mime_content_transfer_py import (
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


class IdentityEncodingsTest(unittest.TestCase):
    def test_sevenbit_roundtrip(self):
        payload = b"hello world\r\n"
        self.assertEqual(encode_sevenbit(payload), payload)
        self.assertEqual(decode_sevenbit(payload), payload)

    def test_eightbit_roundtrip(self):
        payload = bytes(range(256))
        self.assertEqual(encode_eightbit(payload), payload)
        self.assertEqual(decode_eightbit(payload), payload)

    def test_binary_roundtrip(self):
        payload = b"\x00\x01\x02\xff\r\n"
        self.assertEqual(encode_binary(payload), payload)
        self.assertEqual(decode_binary(payload), payload)

    def test_identity_functions_copy_input(self):
        # The identity encoders must not return a mutable view of the
        # caller's buffer; they return a fresh bytes object.
        payload = bytearray(b"abc")
        result = encode_sevenbit(payload)
        self.assertIsInstance(result, bytes)
        self.assertEqual(result, b"abc")


class Base64Test(unittest.TestCase):
    def test_encode_appends_newline(self):
        self.assertEqual(encode_base64(b"hello"), b"aGVsbG8=\n")

    def test_empty_input(self):
        self.assertEqual(encode_base64(b""), b"\n")
        self.assertEqual(decode_base64(b""), b"")

    def test_decode_ignores_whitespace(self):
        wrapped = b"aGVs\r\nbG8=\n"
        self.assertEqual(decode_base64(wrapped), b"hello")

    def test_decode_rejects_invalid_alphabet(self):
        with self.assertRaises(ValueError):
            decode_base64(b"not valid base64!")

    def test_roundtrip_binary(self):
        payload = bytes(range(256))
        self.assertEqual(decode_base64(encode_base64(payload)), payload)


class QuotedPrintableTest(unittest.TestCase):
    def test_plain_ascii_is_unchanged(self):
        self.assertEqual(encode_quoted_printable(b"hello"), b"hello")

    def test_equals_is_escaped(self):
        encoded = encode_quoted_printable(b"a=b")
        self.assertEqual(encoded, b"a=3Db")
        self.assertEqual(decode_quoted_printable(encoded), b"a=b")

    def test_roundtrip_binary(self):
        # Binary data forces escaping of CR, LF, and high bytes.
        payload = bytes(range(256))
        encoded = encode_quoted_printable(payload)
        self.assertEqual(decode_quoted_printable(encoded), payload)

    def test_soft_break_across_lines(self):
        # A payload longer than 76 characters must be soft-wrapped.
        payload = b"x" * 200
        encoded = encode_quoted_printable(payload)
        self.assertIn(b"=\n", encoded)
        self.assertEqual(decode_quoted_printable(encoded), payload)

    def test_decode_accepts_crlf_soft_break(self):
        encoded = b"abc=\r\ndef"
        self.assertEqual(decode_quoted_printable(encoded), b"abcdef")

    def test_decode_accepts_lf_soft_break(self):
        encoded = b"abc=\ndef"
        self.assertEqual(decode_quoted_printable(encoded), b"abcdef")


class DispatchTest(unittest.TestCase):
    def test_encode_dispatch(self):
        self.assertEqual(encode("base64", b"hi"), b"aGk=\n")
        self.assertEqual(encode("7bit", b"hi"), b"hi")
        self.assertEqual(encode("8BIT", b"hi"), b"hi")
        self.assertEqual(encode("Binary", b"hi"), b"hi")
        self.assertEqual(encode("quoted-printable", b"a=b"), b"a=3Db")

    def test_decode_dispatch(self):
        self.assertEqual(decode("base64", b"aGk="), b"hi")
        self.assertEqual(decode("quoted-printable", b"a=3Db"), b"a=b")
        self.assertEqual(decode("binary", b"\x00"), b"\x00")

    def test_unknown_encoding_raises(self):
        with self.assertRaises(ValueError):
            encode("rot13", b"hi")
        with self.assertRaises(ValueError):
            decode("rot13", b"hi")

    def test_dispatch_roundtrip_for_every_encoding(self):
        payload = b"The quick brown fox jumps over the lazy dog.\r\n"
        for name in ("7bit", "8bit", "binary", "base64", "quoted-printable"):
            with self.subTest(encoding=name):
                self.assertEqual(decode(name, encode(name, payload)), payload)


if __name__ == "__main__":
    unittest.main()
