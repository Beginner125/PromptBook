"""docs 同步检查的规则。"""

from __future__ import annotations

import unittest

from scripts.check_docs_sync import MAPPING, missing_translations, unmapped


class DocsSyncTest(unittest.TestCase):
    """只要中文改了，英文必须同批改。"""

    def test_pair_is_fine(self) -> None:
        source, target = next(iter(MAPPING.items()))
        self.assertEqual(missing_translations([source, target]), [])

    def test_missing_translation(self) -> None:
        source = next(iter(MAPPING))
        self.assertEqual(missing_translations([source]), [source])

    def test_english_only_change(self) -> None:
        target = next(iter(MAPPING.values()))
        self.assertEqual(missing_translations([target]), [])

    def test_unrelated_files(self) -> None:
        self.assertEqual(missing_translations(["README.md", "promptbook/build.py"]), [])

    def test_unmapped_new_doc(self) -> None:
        self.assertEqual(unmapped(["docs/03_新文档.md"]), ["docs/03_新文档.md"])

    def test_mapped_doc_is_not_unmapped(self) -> None:
        self.assertEqual(unmapped(list(MAPPING)), [])


if __name__ == "__main__":
    unittest.main()
