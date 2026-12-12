"""Unit tests for the data layer (models.py). Run with:  python -m unittest"""
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models import Book, BookNotFoundError, Library  # noqa: E402


class BookTests(unittest.TestCase):
    def test_valid_book_strips_text_and_converts_numbers(self):
        book = Book("  Dune ", " Frank Herbert", "sci-fi ", "1965", "5")
        self.assertEqual((book.title, book.author, book.genre), ("Dune", "Frank Herbert", "sci-fi"))
        self.assertEqual((book.year, book.rating), (1965, 5))
        self.assertEqual(book.key, "dune")
        self.assertEqual(book.stars, "★★★★★")

    def test_rating_defaults_to_zero(self):
        self.assertEqual(Book("A", "B", "C", 2000).rating, 0)
        self.assertEqual(Book("A", "B", "C", 2000, "").rating, 0)

    def test_invalid_input_raises_value_error(self):
        next_year = datetime.now().year + 1
        bad = [
            ("", "B", "C", 2000, 0),        # empty title
            ("A", "  ", "C", 2000, 0),      # blank author
            ("A", "B", "C", "abc", 0),      # year not a number
            ("A", "B", "C", next_year, 0),  # year in the future
            ("A", "B", "C", -1, 0),         # negative year
            ("A", "B", "C", 2000, 6),       # rating too high
            ("A", "B", "C", 2000, "x"),     # rating not a number
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Book(*args)


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "library.csv"
        self.lib = Library(self.path)
        self.lib.add(Book("Clean Code", "Robert C. Martin", "programming", 2008, 3))
        self.lib.add(Book("1984", "George Orwell", "novel", 1949, 5))
        self.lib.add(Book("Animal Farm", "George Orwell", "novel", 1945, 4))

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_returns_whether_book_is_new(self):
        self.assertTrue(self.lib.add(Book("Dune", "Frank Herbert", "sci-fi", 1965)))
        self.assertFalse(self.lib.add(Book("DUNE", "Frank Herbert", "sci-fi", 1965, 5)))
        self.assertEqual(self.lib.get("dune").rating, 5)
        self.assertEqual(len(self.lib.books), 4)

    def test_get_and_remove_ignore_case(self):
        self.assertEqual(self.lib.get("clean code").title, "Clean Code")
        self.assertEqual(self.lib.remove("  CLEAN CODE ").title, "Clean Code")
        with self.assertRaises(BookNotFoundError):
            self.lib.get("Clean Code")
        with self.assertRaises(BookNotFoundError):
            self.lib.remove("Clean Code")

    def test_search(self):
        self.assertEqual({b.title for b in self.lib.search_by_author("orwell")}, {"1984", "Animal Farm"})
        self.assertEqual([b.title for b in self.lib.search_by_title("clean")], ["Clean Code"])
        self.assertEqual(len(self.lib.search("george")), 2)
        for method in (self.lib.search_by_title, self.lib.search_by_author, self.lib.search):
            with self.subTest(method=method.__name__):
                with self.assertRaises(BookNotFoundError):
                    method("nothing like this")
                with self.assertRaises(BookNotFoundError):
                    method("   ")

    def test_sorted_books(self):
        self.assertEqual([b.year for b in self.lib.sorted_books("year")], [1945, 1949, 2008])
        self.assertEqual([b.rating for b in self.lib.sorted_books("rating", reverse=True)], [5, 4, 3])
        with self.assertRaises(ValueError):
            self.lib.sorted_books("pages")

    def test_save_and_load_round_trip(self):
        self.assertEqual(self.lib.save(), 3)
        loaded = Library(self.path)
        self.assertEqual(loaded.load(), 3)
        self.assertEqual(loaded.get("1984").to_row(), ["1984", "George Orwell", "novel", 1949, 5])
        self.assertEqual(loaded.load_warnings, [])

    def test_load_missing_file_gives_empty_library(self):
        lib = Library(Path(self.tmp.name) / "missing.csv")
        self.assertEqual(lib.load(), 0)
        self.assertEqual(lib.books, {})

    def test_load_skips_bad_rows_and_old_files_without_rating(self):
        self.path.write_text(
            "title,author,genre,year\n"
            "Dune,Frank Herbert,sci-fi,1965\n"
            "Bad,Someone,drama,not-a-year\n",
            encoding="utf-8",
        )
        lib = Library(self.path)
        self.assertEqual(lib.load(), 1)
        self.assertEqual(lib.get("dune").rating, 0)
        self.assertEqual(len(lib.load_warnings), 1)
        self.assertIn("line 3", lib.load_warnings[0])


if __name__ == "__main__":
    unittest.main()
