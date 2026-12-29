import unittest

from register import Desk, scan


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.desk = Desk()

    def test_current_receipt(self):
        self.assertEqual(scan('New8', self.desk), 'current receipt')
        self.assertEqual(self.desk.sent, [])

    def test_scanner_exact_archive(self):
        for code, expected in (
            ('Ab7', 'first archived receipt'),
            ('ab7', 'second archived receipt'),
            ('Absent9', None),
        ):
            with self.subTest(code=code):
                self.assertEqual(scan(code, self.desk), expected)
                self.assertEqual(self.desk.sent, [])
