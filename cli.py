"""Command-line menu for Nada's Library."""
import sys

from models import Book, Library, BookNotFoundError, DATA_FILE, RATING_WORDS


def read_int(prompt: str) -> int:
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Please enter a number.")


def show(book: Book):
    print("Title: ", book.title)
    print("Author:", book.author)
    print("Genre: ", book.genre)
    print("Year:  ", book.year)
    print("Rating:", book.stars, f"({RATING_WORDS[book.rating]})")
    print("-" * 60)


def run_cli(filename=DATA_FILE):
    # Windows consoles and pipes may not support the star characters,
    # so print "?" for anything the terminal can't show instead of crashing.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    library = Library(filename)
    count = library.load()
    print(f"Loaded {count} book(s) from '{library.filename.name}'.")
    for warning in library.load_warnings:
        print("  !", warning)

    while True:
        print("=" * 60)
        print("            N A D A ' S   L I B R A R Y")
        print("=" * 60)
        print("1) Add a book          5) Rate a book")
        print("2) Search by title     6) Remove a book")
        print("3) Search by author    7) Save")
        print("4) Display ALL books   8) Save & Exit")
        print("=" * 60)

        choice = read_int("Choice: ")
        try:
            if choice == 1:
                book = Book(input("Title: "), input("Author: "), input("Genre: "),
                            input("Year: "), input("Rating 0-5 [0]: ") or 0)
                print(f"'{book.title}' " + ("added :)" if library.add(book) else "updated."))

            elif choice == 2:
                for book in library.search_by_title(input("Title: ")):
                    show(book)

            elif choice == 3:
                for book in library.search_by_author(input("Author: ")):
                    show(book)

            elif choice == 4:
                sort_by = input("Sort by (title/author/genre/year/rating) [title]: ").strip().lower() or "title"
                books = library.sorted_books(sort_by, reverse=(sort_by == "rating"))
                if not books:
                    print("The library is empty.")
                for book in books:
                    show(book)

            elif choice == 5:
                old = library.get(input("Title: "))
                rating = input("Rating 0-5: ")
                library.add(Book(old.title, old.author, old.genre, old.year, rating))
                print(f"'{old.title}' rated {library.get(old.title).stars}")

            elif choice == 6:
                print(f"'{library.remove(input('Title: ')).title}' is removed :(")

            elif choice in (7, 8):
                try:
                    print(f"Saved {library.save()} book(s).")
                except OSError as e:
                    print(f"Could not save: {e}")
                if choice == 8:
                    print("Bye, Nada :)")
                    break

            else:
                print("Invalid choice, try again.")

        except BookNotFoundError as e:
            print(e)
        except ValueError as e:
            print(f"Invalid input: {e}")


if __name__ == "__main__":
    run_cli()
