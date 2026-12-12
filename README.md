<p align="center">
  <img src="screenshots/banner.png" alt="Nada's Library: the entrance hall" width="100%">
</p>

<h1 align="center">Nada's Library</h1>

<p align="center">
  <em>A personal library manager dressed as an old Victorian library.<br>
  Walk into the hall, open the leather-bound catalogue, and turn its pages.</em>
</p>

<p align="center">
  <a href="https://github.com/nadda2005/library/actions/workflows/tests.yml"><img src="https://github.com/nadda2005/library/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.8%2B-8C6A26?logo=python&logoColor=white" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/GUI-Tkinter-7B1E1E" alt="Tkinter">
  <img src="https://img.shields.io/badge/dependencies-none-2F5A3F" alt="No dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-24365A" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#%EF%B8%8F-quick-start">Quick start</a> ·
  <a href="#-features">Features</a> ·
  <a href="#%EF%B8%8F-how-it-is-built">How it is built</a> ·
  <a href="#-the-assignment">The assignment</a>
</p>

---

<p align="center">
  <img src="screenshots/demo.gif" alt="Entering the library, opening the catalogue and turning its pages" width="85%">
</p>

An object-oriented programming course project in Python. The books live in a CSV file, and you can manage them from an illustrated desktop app or from a command-line menu.

Everything you see is **drawn in code** with Tkinter's `Canvas`: the hall in perspective, the damask wallpaper, the aged paper, the candle, the quill and the turning pages. There are no image files, and nothing to install beyond Python itself.

## ✒️ Quick start

```bash
git clone https://github.com/nadda2005/library.git
cd library
python main.py
```

| Command | What it opens |
|:--|:--|
| `python main.py` | The app, starting at the entrance hall |
| `python main.py --no-intro` | The app, straight to the catalogue |
| `python main.py --cli` | The command-line menu |

On Windows you can also double-click `run_windows.bat`; on macOS and Linux, run `bash run_mac_linux.sh`. You need **Python 3.8 or newer**. On Linux, install Tkinter with `sudo apt install python3-tk`.

## 📜 Features

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="screenshots/catalogue.png" alt="The catalogue">
      <h3>The catalogue is a real book</h3>
      Its leather cover swings open, and each spread lists your books with their genre, year and stars. Click a book to amend it on the card, or right-click it to rate, filter or remove it.
    </td>
    <td width="50%" valign="top">
      <img src="screenshots/page_turn.png" alt="A page turning">
      <h3>Pages that turn</h3>
      Fold back a page corner, or use <kbd>←</kbd> <kbd>→</kbd>, <kbd>Page Up</kbd> <kbd>Page Down</kbd> or the mouse wheel. The leaf lifts from the spine and casts a shadow as it turns.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="screenshots/night.png" alt="Night mode">
      <h3>Day and night</h3>
      Switch to night mode with <kbd>Ctrl</kbd>+<kbd>D</kbd> and read by candlelight. The candle's flame flickers in the header.
    </td>
    <td width="50%" valign="top">
      <img src="screenshots/shelf_hover.png" alt="The bookshelf in the header">
      <h3>A shelf of spines</h3>
      Every book stands on the shelf in its genre's colour, with gilt bands. Hover over a spine to read its title, and click it to turn straight to its page. A gilt dot marks a rated book.
    </td>
  </tr>
</table>

**And also:**

- 🔍 **Search** by title, author or both, as you type
- 🎀 **Genre ribbons** and a genre-mix bar to show one genre at a time
- ↕️ **Sorting** by title, author, genre, year or rating, from the top of the left page
- ⭐ **Star ratings** from 0 to 5, with a hover preview
- ↩️ **Undo** after removing a book
- ⚠️ **Inline validation**: the wrong field is outlined in red and the error is explained on the card
- 💾 A reminder to save if you close the window with unsaved changes

<details>
<summary><b>⌨️ Keyboard shortcuts</b></summary>
<br>

| Keys | Action |
|:--|:--|
| <kbd>Enter</kbd> | Add or update the book in the form |
| <kbd>←</kbd> <kbd>→</kbd> or <kbd>Page Up</kbd> <kbd>Page Down</kbd> | Turn the pages |
| <kbd>↑</kbd> <kbd>↓</kbd> | Select the previous or next book |
| <kbd>Ctrl</kbd>+<kbd>N</kbd> | New book (clear the form) |
| <kbd>Ctrl</kbd>+<kbd>F</kbd> | Search |
| <kbd>Ctrl</kbd>+<kbd>S</kbd> | Save |
| <kbd>Ctrl</kbd>+<kbd>D</kbd> | Day / night mode |
| <kbd>Delete</kbd> | Remove the selected book |
| <kbd>Esc</kbd> | Clear the search and filters |

On macOS, <kbd>Cmd</kbd> works in place of <kbd>Ctrl</kbd>.
</details>

## 🏛️ How it is built

The code has three layers, and only the bottom one knows about books and files:

```
main.py ──► gui.py  (Tkinter app)  ─┐
        └─► cli.py  (text menu)    ─┴─► models.py  (Book, Library, BookNotFoundError)
                                                    └─► library.csv
```

`models.py` never prints anything or touches the GUI. Its methods return values or raise exceptions, and the GUI and the CLI each decide how to show them. That is why one `Library` class drives both interfaces, and why it can be tested on its own.

<details>
<summary><b>Inside <code>gui.py</code></b></summary>
<br>

| Class | What it does |
|:--|:--|
| `Intro` | Draws the entrance hall with a simple 3-D projection (`x = cx + X·cx/Z`) and zooms into it when you enter |
| `BookView` | The catalogue: lays out the books page by page, and animates the page turns and the opening cover |
| `LibraryApp` | The window: the card, the shelf, search, ribbons, and every action (add, rate, remove, undo, save) |
| `FlatButton`, `StarRating` | Small reusable widgets |

A turning page is drawn frame by frame. The leaf rotates around the spine by an angle θ, so its free edge sits at `spine + width·cos θ`. It is shaded darker as it stands upright, and it casts a shadow on the page beneath it.

The titles use a blackletter font when your system has one (Old English Text MT on Windows, Apple Chancery on macOS), and a serif font otherwise.
</details>

<details>
<summary><b>Project structure</b></summary>
<br>

```
library/
├── main.py                 # start here: the GUI, --no-intro, or --cli for the menu
├── models.py               # Book, Library, BookNotFoundError (data + file handling)
├── gui.py                  # the Victorian Tkinter interface
├── cli.py                  # command-line menu
├── library.csv             # your books (25 sample books included)
├── Nadas_Library.ipynb     # the same code as a notebook
├── tests/test_models.py    # unit tests for models.py
├── run_windows.bat         # double-click launcher (Windows)
├── run_mac_linux.sh        # launcher (macOS / Linux)
└── screenshots/            # the images in this README
```

To start with an empty library, delete `library.csv`.
</details>

## 🎓 The assignment

The brief was a personal library management system in Python, using classes, a data structure, file handling, exception handling and a user menu, with a GUI and ratings as optional extensions.

<details>
<summary><b>Where each requirement is covered</b></summary>
<br>

| Requirement | Where |
|:--|:--|
| `Book` class (title, author, genre, year) | `models.py`. Each book also has a 0–5 rating. |
| `Library` class: add, remove, search by title / author, display | `models.py`: `add`, `remove`, `search_by_title`, `search_by_author`, `search`, `sorted_books` |
| Data structure | A dictionary `{title in lowercase: Book}`, so lookups are fast and searches ignore capital letters |
| File handling | `Library.save()` and `Library.load()` use `library.csv`. Older files without a rating column still load. |
| Exception handling | `ValueError` for bad input, the custom `BookNotFoundError`, and `FileNotFoundError` / `OSError` for files. Bad rows in the CSV are skipped and reported. |
| User interaction | The command-line menu (`cli.py`) and the GUI (`gui.py`) |
| Extensions | An illustrated GUI, ratings, sorting by any column |

The notebook `Nadas_Library.ipynb` has the same code in cells. Open it in Jupyter or VS Code and click Run All. Colab can't open windows, so only the command-line menu works there.
</details>

## 🧪 Tests

```bash
python -m unittest discover -s tests -v
```

The data layer has unit tests that use only the standard library. They run on GitHub Actions on every push.

## 📄 License

[MIT](LICENSE) © 2026 Nada
