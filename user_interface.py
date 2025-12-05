from ngram import NgramCharacterModel
import curses
import re
import sys
import os
from typing import List
import math

class TerminalUI:
    def __init__(self, prediction_model, text_content=None):
        self.screen = None
        self.suggestions = []
        self.current_suggestion_idx = 0
        self.scores = []
        # Use text_content for the static text displayed in the Text Content panel.
        self.text_content = text_content if text_content is not None else ""
        # The input panel starts empty.
        self.user_input = ""
        self.cursor_pos = 0
        self.cursor_row = 1

        self.suggestions_panel = None
        self.text_panel = None
        self.input_panel = None
        self.scores_panel = None

        self.prediction_model = prediction_model

        # Counters for score metrics (from auto.py)
        self.total_letter_keys = 0
        self.total_tab_keys = 0
        self.total_words = 0

    def calculate_scores(self, text: str) -> List:
        """
        Calculate scores based on the current input.
        Metrics:
         - Total number of letter keys typed.
         - Total number of Tab key presses.
         - Average letters per word (total manually typed letters / total letters in words).
         - Average Tabs per word (total Tab key presses / total words).
        """
        words = text.split()
        total_words = len(words)
        total_letters_in_words = sum(len(word) for word in words)
        avg_letter_ratio = (self.total_letter_keys / total_letters_in_words) if total_letters_in_words > 0 else 0
        avg_tabs_per_word = (self.total_tab_keys / total_words) if total_words > 0 else 0
        return [self.total_letter_keys, self.total_tab_keys, round(avg_letter_ratio, 2), round(avg_tabs_per_word, 2)]

    def find_last_word_start(self, text: str, cursor_pos: int) -> int:
        """Find the start position of the last word being typed."""
        if cursor_pos == 0:
            return 0
        text_before_cursor = text[:cursor_pos]
        match = re.search(r"[^\s]*$", text_before_cursor)
        if match:
            return cursor_pos - len(match.group(0))
        return cursor_pos

    def get_current_word(self) -> str:
        """Get the current word being typed."""
        word_start = self.find_last_word_start(self.user_input, self.cursor_pos)
        return self.user_input[word_start:self.cursor_pos]

    def replace_current_word(self, new_word: str) -> None:
        """Replace the current word with a suggestion."""
        word_start = self.find_last_word_start(self.user_input, self.cursor_pos)
        self.user_input = (
            self.user_input[:word_start] + new_word + self.user_input[self.cursor_pos:]
        )
        self.cursor_pos = word_start + len(new_word)

    def draw_suggestions_panel(self) -> None:
        """Draw the suggestions panel (top panel)."""
        h, w = self.suggestions_panel.getmaxyx()
        self.suggestions_panel.erase()
        self.suggestions_panel.box()
        self.suggestions_panel.addstr(0, 2, " Suggestions ")
        if not self.suggestions:
            self.suggestions_panel.addstr(1, 2, "No suggestions")
        else:
            display_text = ""
            for i, suggestion in enumerate(self.suggestions):
                if i == self.current_suggestion_idx:
                    display_text += f"[{suggestion}] "
                else:
                    display_text += f"{suggestion} "
            if len(display_text) > w - 4:
                display_text = display_text[:w - 7] + "..."
            self.suggestions_panel.addstr(1, 2, display_text)
        self.suggestions_panel.noutrefresh()

    def draw_text_panel(self) -> None:
        """Draw the text panel (second panel)."""
        h, w = self.text_panel.getmaxyx()
        self.text_panel.erase()
        self.text_panel.box()
        self.text_panel.addstr(0, 2, " Text Content ")
        # Display the provided static text content.
        words = self.text_content.split()
        lines = []
        current_line = ""
        for word in words:
            if len(current_line + " " + word) > w - 4:
                lines.append(current_line)
                current_line = word
            else:
                if current_line:
                    current_line += " " + word
                else:
                    current_line = word
        if current_line:
            lines.append(current_line)
        for i, line in enumerate(lines):
            if i < h - 2:
                self.text_panel.addstr(i + 1, 2, line)
        self.text_panel.noutrefresh()

    def draw_input_panel(self) -> None:
        """Draw the input panel (third panel)."""
        h, w = self.input_panel.getmaxyx()
        self.input_panel.erase()
        self.input_panel.box()
        self.input_panel.addstr(0, 2, " Input ")
        prompt = "> "
        prompt_len = len(prompt)
        available_width = w - 4
        first_line_width = available_width - prompt_len
        lines = []
        text = self.user_input
        # First line with prompt.
        first_line_text = text[:first_line_width] if len(text) > 0 else ""
        lines.append(first_line_text)
        current_pos = len(first_line_text)
        while current_pos < len(text) and len(lines) < h - 2:
            next_chunk = text[current_pos:current_pos + available_width]
            lines.append(next_chunk)
            current_pos += len(next_chunk)
        for i, line in enumerate(lines):
            if i >= h - 2:
                break
            if i == 0:
                self.input_panel.addstr(i + 1, 2, prompt + line)
            else:
                self.input_panel.addstr(i + 1, 2, line)
        # Calculate the cursor's position.
        if self.cursor_pos <= first_line_width:
            cursor_y = 1
            cursor_x = 2 + prompt_len + self.cursor_pos
        else:
            pos = self.cursor_pos - first_line_width
            cursor_y = 2 + (pos // available_width)
            cursor_x = 2 + (pos % available_width)
        cursor_y = min(cursor_y, h - 2)
        cursor_x = min(cursor_x, w - 2)
        self.cursor_row = cursor_y
        self.cursor_col = cursor_x
        try:
            self.input_panel.move(cursor_y, cursor_x)
        except:
            self.input_panel.move(1, 2 + prompt_len)
        self.input_panel.noutrefresh()

    def draw_scores_panel(self) -> None:
        """Draw the scores panel (bottom panel)."""
        h, w = self.scores_panel.getmaxyx()
        self.scores_panel.erase()
        self.scores_panel.box()
        self.scores_panel.addstr(0, 2, " Scores ")
        # Score labels based on auto.py metrics.
        score_labels = ["Letters", "Tabs", "AvgLetters/Word", "AvgTabs/Word"]
        if self.scores and len(self.scores) == len(score_labels):
            display_text = " | ".join(
                f"{label}: {score}" for label, score in zip(score_labels, self.scores)
            )
        else:
            display_text = "No scores yet"
        if len(display_text) > w - 4:
            display_text = display_text[:w - 7] + "..."
        self.scores_panel.addstr(1, (w - len(display_text)) // 2, display_text)
        self.scores_panel.noutrefresh()

    def handle_input(self, key) -> bool:
        """Handle user input keys and update score counters."""
        if key == curses.KEY_RESIZE:
            return True
        if key == 27:  # Esc key
            return False
        if key == 9:  # Tab key
            if self.suggestions:
                self.current_suggestion_idx = (self.current_suggestion_idx + 1) % len(self.suggestions)
            self.total_tab_keys += 1
            # Update scores after a Tab press.
            self.scores = self.calculate_scores(self.user_input)
            return True
        if key == 10:  # Enter key
            if self.suggestions and self.current_suggestion_idx < len(self.suggestions):
                self.replace_current_word(self.suggestions[self.current_suggestion_idx])
                self.suggestions = []
                self.current_suggestion_idx = 0
            self.total_words += 1
            # Update scores after word completion.
            self.scores = self.calculate_scores(self.user_input)
            return True
        if key == curses.KEY_BACKSPACE or key == 127 or key == 8:
            if self.cursor_pos > 0:
                self.user_input = (
                    self.user_input[:self.cursor_pos - 1] + self.user_input[self.cursor_pos:]
                )
                self.cursor_pos -= 1
                current_word = self.get_current_word()
                self.suggestions = self.prediction_model.predict_top_words(current_word)
                self.current_suggestion_idx = 0
                self.scores = self.calculate_scores(self.user_input)
            return True
        if key == curses.KEY_LEFT:
            if self.cursor_pos > 0:
                self.cursor_pos -= 1
                current_word = self.get_current_word()
                self.suggestions = self.prediction_model.predict_top_words(current_word)
                self.current_suggestion_idx = 0
            return True
        if key == curses.KEY_RIGHT:
            if self.cursor_pos < len(self.user_input):
                self.cursor_pos += 1
                current_word = self.get_current_word()
                self.suggestions = self.prediction_model.predict_top_words(current_word)
                self.current_suggestion_idx = 0
            return True
        if 32 <= key <= 126:
            char = chr(key)
            self.user_input = (
                self.user_input[:self.cursor_pos] + char + self.user_input[self.cursor_pos:]
            )
            self.cursor_pos += 1
            # Count letter keys if the character is alphabetical.
            if char.isalpha():
                self.total_letter_keys += 1
            current_word = self.get_current_word()
            self.suggestions = self.prediction_model.predict_top_words(current_word)
            self.current_suggestion_idx = 0
            self.scores = self.calculate_scores(self.user_input)
        return True

    def run(self) -> None:
        """Main function to run the terminal UI."""
        try:
            self.screen = curses.initscr()
            curses.noecho()
            curses.cbreak()
            curses.start_color()
            self.screen.keypad(True)
            curses.curs_set(1)
            curses.init_pair(1, curses.COLOR_WHITE, curses.COLOR_BLUE)
            max_y, max_x = self.screen.getmaxyx()

            suggestions_height = 3
            text_height = (max_y - 6) // 2
            input_height = (max_y - 6) // 2
            scores_height = 3

            self.suggestions_panel = curses.newwin(suggestions_height, max_x, 0, 0)
            self.text_panel = curses.newwin(text_height, max_x, suggestions_height, 0)
            self.input_panel = curses.newwin(input_height, max_x, suggestions_height + text_height, 0)
            self.scores_panel = curses.newwin(scores_height, max_x, suggestions_height + text_height + input_height, 0)

            self.draw_suggestions_panel()
            self.draw_text_panel()
            self.draw_input_panel()
            self.draw_scores_panel()

            self.input_panel.move(1, 4)
            curses.doupdate()

            running = True
            while running:
                try:
                    self.input_panel.move(self.cursor_row, self.cursor_col)
                except:
                    self.input_panel.move(1, 4)
                self.input_panel.noutrefresh()
                curses.doupdate()

                key = self.screen.getch()
                running = self.handle_input(key)

                if key == curses.KEY_RESIZE:
                    max_y, max_x = self.screen.getmaxyx()
                    suggestions_height = 3
                    text_height = (max_y - 6) // 2 + 2
                    input_height = (max_y - 6) // 2 + 1
                    scores_height = 3
                    self.suggestions_panel = curses.newwin(suggestions_height, max_x, 0, 0)
                    self.text_panel = curses.newwin(text_height, max_x, suggestions_height, 0)
                    self.input_panel = curses.newwin(input_height, max_x, suggestions_height + text_height, 0)
                    self.scores_panel = curses.newwin(scores_height, max_x, suggestions_height + text_height + input_height, 0)

                self.draw_suggestions_panel()
                self.draw_text_panel()
                self.draw_input_panel()
                self.draw_scores_panel()

                try:
                    self.input_panel.move(self.cursor_row, self.cursor_col)
                    self.input_panel.noutrefresh()
                except:
                    pass
                curses.doupdate()

        finally:
            if self.screen:
                curses.nocbreak()
                self.screen.keypad(False)
                curses.echo()
                curses.endwin()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python user_interface.py <path_to_corpus_folder/file>")
        sys.exit(1)

    if sys.argv[1].endswith(".txt"):
        corpus_file_path = sys.argv[1]
        try:
            with open(corpus_file_path, "r", encoding="utf-8", errors="ignore") as file:
                corpus = file.read()
        except FileNotFoundError:
            print(f"File not found: {corpus_file_path}")
            sys.exit(1)
    else:
        corpus_folder_path = sys.argv[1]
        corpus_file_path_list = sorted(os.listdir(corpus_folder_path))
        corpus_file_path_list = [
            os.path.join(corpus_folder_path, file_path)
            for file_path in corpus_file_path_list
        ]
        corpus = ""
        for corpus_file_path in corpus_file_path_list:
            try:
                with open(corpus_file_path, "r", encoding="utf-8", errors="ignore") as file:
                    cur_corpus = file.read()
            except FileNotFoundError:
                print(f"File not found: {corpus_file_path}")
                sys.exit(1)
            corpus += cur_corpus

    n = 10
    model = NgramCharacterModel(corpus, n)
    # Pass your desired static text for the Text Content panel.
    target_text = "On a brisk autumn morning, the golden leaves danced playfully in the cool breeze, while sunlit paths invited wandering souls to explore the quiet neighborhood. Birds sang melodious tunes from ancient trees, each note echoing through the crisp air. Curious children skipped along winding trails, discovering hidden corners and secret gardens. Neighbors greeted one another with warm smiles and gentle nods. The town, alive with quiet energy and subtle wonder, celebrated nature's ever-changing palette. Every moment felt precious, as if time itself had slowed to admire the beauty of an ordinary day. In that silence, dreams blossomed with vibrant hope."
    ui = TerminalUI(model, text_content=target_text)
    ui.run()



#test_paragraph : 
# The next morning King Charles I was hailed by a strong guard before the high court which was to judge him. All London was crowding to the doors of the house. The throng was terrifying, and it was not till after much pushing and lot of fighting that our friends reached their destination. When they did so they found the three lower rows of benches already occupied; but being anxious not to be too conspicuous, all, with the exception of Porthos, who had a fancy to display his red doublet, were quite satisfied with their places, the more so as chance had brought them to the centre of their row, so that they were exactly opposite to the arm-chair prepared for the royal prisoner.

#own_paragraph :
# On a brisk autumn morning, the golden leaves danced playfully in the cool breeze, while sunlit paths invited wandering souls to explore the quiet neighborhood. Birds sang melodious tunes from ancient trees, each note echoing through the crisp air. Curious children skipped along winding trails, discovering hidden corners and secret gardens. Neighbors greeted one another with warm smiles and gentle nods. The town, alive with quiet energy and subtle wonder, celebrated nature's ever-changing palette. Every moment felt precious, as if time itself had slowed to admire the beauty of an ordinary day. In that silence, dreams blossomed with vibrant hope.