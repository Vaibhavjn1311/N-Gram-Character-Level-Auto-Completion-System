# 🚀 N-Gram Character-Level Auto-Completion System

This project implements a character-level **N-Gram language model** for intelligent word auto-completion.  
It includes a **real-time terminal UI** that generates live word suggestions as the user types and computes key performance metrics such as total letters typed, total Tab presses, and averages per word.  
This work corresponds to **Problem 2** of the SMAI Course Assignment.

---

## 📦 Installation & Setup

### ✔ Requirements
- Python 3.8+
- Linux or macOS (Windows terminal does NOT support curses)
- A text corpus (one or more `.txt` files)

### ✔ Preparing the Corpus

The autocomplete system requires a text corpus for training.
You can use:

Option 1 — A single .txt file

Example:
```
english.txt
```

Option 2 — A folder containing several .txt files

Example:
```
corpus/
   file1.txt
   file2.txt
   file3.txt
```
Add your own text files inside the corpus/ folder as needed.

### Running the Auto-Completion Interface

You can run the system in two ways:

1️⃣ Run using a single corpus file
```bash
python3 user_interface.py english.txt
```

2️⃣ Run using a folder of corpus files
```bash
python3 user_interface.py corpus/
```

When executed, the script will:
Load all the text from the given file/folder
Train the N-Gram model
Launch a real-time terminal-based auto-complete interface

### Using the Terminal UI

When the UI opens, use the following controls:

| Key         | Action                                |
|------------|----------------------------------------|
| Type normally | Suggestions appear in real time    |
| `TAB`      | Cycle through suggestions              |
| `ENTER`    | Accept selected suggestion             |
| `BACKSPACE`| Delete character + refresh suggestions |
| `← / →`    | Move cursor left or right              |
| `ESC`      | Exit the interface                     |



The bottom panel displays the following real-time metrics:
- **Total letters typed**
- **Total Tab presses**
- **Average letters per word**
- **Average tabs per word**

These metrics are required for assignment evaluation.
