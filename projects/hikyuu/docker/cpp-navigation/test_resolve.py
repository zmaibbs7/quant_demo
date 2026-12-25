"""Run with python3 -B docker/cpp-navigation/test_resolve.py after make fetch."""
import unittest
from pathlib import Path

from resolve import resolve

SRC = Path(__file__).resolve().parents[2] / "src"


def jump(text, name):
    offset = text.index(name + "(")
    before = text[:offset]
    column = len(before.split("\n")[-1].encode("utf-16-le")) // 2
    result = resolve(SRC / "hikyuu", text, name, before.count("\n") + 1, column)
    if result:
        file, line, col = result
        return Path(file).read_text().splitlines()[line][col:]


class Navigation(unittest.TestCase):
    def test_demo(self):
        text = (SRC / "demo/02_ma_crossover/main.py").read_text()
        for name, signature in [
            ("Stock", "Stock::Stock(const string& market"),
            ("set_krecord_list", "Stock::setKRecordList(KRecordList&&"),
            ("get_kdata", "Stock::getKData("),
            ("MA", "IMa::_calculate("),
        ]:
            with self.subTest(name=name):
                self.assertTrue(jump(text, name).startswith(signature))

    def test_native_list(self):
        text = """from hikyuu import Stock as Security, KRecordList
s = Security("SIM", "1", "示例")
s.set_krecord_list(KRecordList(), "DAY")
"""
        self.assertIn("const KRecordList&", jump(text, "set_krecord_list"))

    def test_unrelated_receiver(self):
        text = "import hikyuu as h\nother = Foreign()\nother.set_krecord_list([])"
        self.assertIsNone(jump(text, "set_krecord_list"))


if __name__ == "__main__":
    unittest.main()
