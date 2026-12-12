"""Data layer for Nada's Library: the Book and Library classes.

No printing or GUI code lives here -- methods return values or raise
exceptions, and the CLI / GUI decide how to show them to the user.
"""
import csv
from datetime import datetime
from pathlib import Path

try:
    DATA_FILE = Path(__file__).with_name("library.csv")   # next to the code
except NameError:                                          # inside a notebook
    DATA_FILE = Path("library.csv")

FIELDS = ("title", "author", "genre", "year", "rating")
RATING_WORDS = ("Not rated", "Didn't like it", "It was OK", "Liked it",
                "Really liked it", "Loved it!")


class BookNotFoundError(Exception):
    """Raised when a book is not in the library."""


class Book:
    def __init__(self, title: str, author: str, genre: str, year: int, rating: int = 0):
        title, author, genre = str(title).strip(), str(author).strip(), str(genre).strip()
        if not title or not author or not genre:
            raise ValueError("Title, author and genre can't be empty.")

        try:
            year = int(year)
        except (TypeError, ValueError):
            raise ValueError("Year must be a whole number.")
        this_year = datetime.now().year
        if not 0 <= year <= this_year:
            raise ValueError(f"Year must be between 0 and {this_year}.")

        try:
            rating = int(rating or 0)
        except (TypeError, ValueError):
            raise ValueError("Rating must be a whole number from 0 to 5.")
        if not 0 <= rating <= 5:
            raise ValueError("Rating must be from 0 to 5.")

        self.title = title
        self.author = author
        self.genre = genre
        self.year = year
        self.rating = rating

    @property
    def key(self) -> str:
        return self.title.lower()

    @property
    def stars(self) -> str:
        return "★" * self.rating + "☆" * (5 - self.rating)

    def to_row(self) -> list:
        return [self.title, self.author, self.genre, self.year, self.rating]

    def __str__(self):
        return f"{self.title} by {self.author} ({self.genre}, {self.year})"


def sort_key(book: Book, field: str):
    value = getattr(book, field)
    return value.lower() if isinstance(value, str) else value


class Library:
    def __init__(self, filename=DATA_FILE):
        self.books = {}                    # key: title in lowercase --> value: Book
        self.filename = Path(filename)
        self.load_warnings = []

    # ---------- add / remove / get ----------
    def add(self, book: Book) -> bool:
        """Adds or replaces a book. Returns True if it was new."""
        is_new = book.key not in self.books
        self.books[book.key] = book
        return is_new

    def remove(self, title: str) -> Book:
        try:
            return self.books.pop(title.strip().lower())
        except KeyError:
            raise BookNotFoundError(f"'{title}' does not exist in the library.")

    def get(self, title: str) -> Book:
        try:
            return self.books[title.strip().lower()]
        except KeyError:
            raise BookNotFoundError(f"'{title}' does not exist in the library.")

    # ---------- search ----------
    def search_by_title(self, text: str) -> list:
        text = text.strip().lower()
        found = [b for b in self.books.values() if text and text in b.title.lower()]
        if not found:
            raise BookNotFoundError(f"No book with a title like '{text}'.")
        return found

    def search_by_author(self, text: str) -> list:
        text = text.strip().lower()
        found = [b for b in self.books.values() if text and text in b.author.lower()]
        if not found:
            raise BookNotFoundError(f"No books by an author like '{text}'.")
        return found

    def search(self, text: str) -> list:
        """Title OR author."""
        text = text.strip().lower()
        found = [b for b in self.books.values()
                 if text and (text in b.title.lower() or text in b.author.lower())]
        if not found:
            raise BookNotFoundError(f"Nothing matches '{text}'.")
        return found

    def sorted_books(self, sort_by: str = "title", reverse: bool = False) -> list:
        if sort_by not in FIELDS:
            raise ValueError(f"You can sort by: {', '.join(FIELDS)}.")
        return sorted(self.books.values(), key=lambda b: sort_key(b, sort_by), reverse=reverse)

    # ---------- file handling ----------
    def save(self) -> int:
        """Writes all books to the CSV file. Raises OSError if it can't."""
        with open(self.filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(FIELDS)
            for book in self.books.values():
                writer.writerow(book.to_row())
        return len(self.books)

    def load(self) -> int:
        """Reads books from the CSV file. A missing file just means an empty library.
        Bad rows are skipped and described in self.load_warnings."""
        self.load_warnings = []
        try:
            with open(self.filename, "r", newline="", encoding="utf-8") as f:
                for line_no, row in enumerate(csv.DictReader(f), start=2):
                    try:
                        self.add(Book(row["title"], row["author"], row["genre"],
                                      row["year"], row.get("rating") or 0))
                    except (KeyError, TypeError, ValueError) as e:
                        self.load_warnings.append(f"line {line_no} skipped: {e}")
        except FileNotFoundError:
            return 0
        return len(self.books)
