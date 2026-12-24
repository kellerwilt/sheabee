import json
import os
import tkinter as tk
from tkinter import messagebox


class WordGame:
    RANKS = [
        (1940, "Queen Bee"),
        (1358, "Genius"),
        (970, "Amazing"),
        (776, "Great"),
        (485, "Nice"),
        (291, "Solid"),
        (155, "Good"),
        (97, "Moving Up"),
        (39, "Good Start"),
        (0, "Beginner"),
    ]

    def __init__(self, word_bank: dict[str, int], pangrams: set[str], save_file: str = "savegame.json"):
        self.default_words = {w.lower(): p for w, p in word_bank.items()}
        self.default_pangrams = {w.lower() for w in pangrams}
        self.save_file = save_file

        # Try to load existing progress; otherwise start fresh
        if not self.load_game():
            self.reset_game()

    def reset_game(self) -> None:
        self.remaining_words = self.default_words.copy()
        self.pangrams = self.default_pangrams.copy()
        self.scored_words: list[str] = []
        self.score = 0
        self.current_rank = self._calculate_rank()
        self.save_game()

    def _calculate_rank(self) -> str:
        for threshold, rank_name in self.RANKS:
            if self.score >= threshold:
                return rank_name
        return "Beginner"

    def save_game(self) -> None:
        """Writes the current game state to a JSON file."""
        data = {
            "remaining_words": self.remaining_words,
            "pangrams": list(self.pangrams),  # JSON uses lists, not sets
            "scored_words": self.scored_words,
            "score": self.score,
        }
        with open(self.save_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load_game(self) -> bool:
        """Loads progress from JSON if a save file exists."""
        if not os.path.exists(self.save_file):
            return False
        try:
            with open(self.save_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.remaining_words = data["remaining_words"]
            self.pangrams = set(data["pangrams"])
            self.scored_words = data["scored_words"]
            self.score = data["score"]
            self.current_rank = self._calculate_rank()
            return True
        except (json.JSONDecodeError, KeyError):
            return False

    def submit_word(self, word: str) -> tuple[bool, str]:
        """Returns (success, feedback_message) so the GUI can display it."""
        cleaned = word.strip().lower()
        if not cleaned:
            return False, "Please enter a word."

        if cleaned in self.scored_words:
            return False, f"You already found '{cleaned}'!"

        if cleaned not in self.remaining_words:
            return False, f"'{cleaned}' is not in the word list."

        points = self.remaining_words.pop(cleaned)
        self.scored_words.append(cleaned)
        self.score += points

        if cleaned in self.pangrams:
            msg = f"★ PANGRAM! '{cleaned.upper()}' (+{points} pts) ★"
        else:
            msg = f"Nice! '{cleaned}' (+{points} pts)"

        new_rank = self._calculate_rank()
        if new_rank != self.current_rank:
            self.current_rank = new_rank
            msg += f"\nRank up! You reached {self.current_rank}!"

        self.save_game()  # Auto-save after every valid word
        return True, msg


class WordGameGUI:
    def __init__(self, root: tk.Tk, game: WordGame):
        self.root = root
        self.game = game
        self.root.title("Word Scoring Game")
        self.root.geometry("420x500")
        self.root.resizable(False, False)

        # Header / Status
        self.rank_label = tk.Label(root, text="", font=("Helvetica", 18, "bold"))
        self.rank_label.pack(pady=(15, 5))

        self.score_label = tk.Label(root, text="", font=("Helvetica", 12))
        self.score_label.pack(pady=(0, 10))

        # Input Row
        input_frame = tk.Frame(root)
        input_frame.pack(pady=10)

        self.entry = tk.Entry(input_frame, font=("Helvetica", 14), width=18)
        self.entry.pack(side=tk.LEFT, padx=5)
        self.entry.bind("<Return>", lambda event: self.on_submit())  # Allow pressing Enter
        self.entry.focus()

        submit_btn = tk.Button(input_frame, text="Submit", font=("Helvetica", 12), command=self.on_submit)
        submit_btn.pack(side=tk.LEFT, padx=5)

        # Feedback Message
        self.feedback_label = tk.Label(root, text="Enter a word to start!", font=("Helvetica", 11), fg="gray", wraplength=380)
        self.feedback_label.pack(pady=10)

        # Found Words Listbox
        tk.Label(root, text="Found Words:", font=("Helvetica", 11, "bold")).pack(anchor="w", padx=30)
        list_frame = tk.Frame(root)
        list_frame.pack(pady=5, fill=tk.BOTH, expand=True, padx=30)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.found_list = tk.Listbox(list_frame, font=("Helvetica", 11), yscrollcommand=scrollbar.set)
        self.found_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.found_list.yview)

        # Reset Button
        reset_btn = tk.Button(root, text="New Game (Reset Progress)", command=self.on_reset)
        reset_btn.pack(pady=12)

        self.refresh_ui()

    def refresh_ui(self) -> None:
        self.rank_label.config(text=f"Rank: {self.game.current_rank}")
        self.score_label.config(
            text=f"Score: {self.game.score}  |  Remaining: {len(self.game.remaining_words)}"
        )

        self.found_list.delete(0, tk.END)
        for word in sorted(self.game.scored_words):
            suffix = " ★" if word in self.game.pangrams else ""
            self.found_list.insert(tk.END, f"{word}{suffix}")

    def on_submit(self) -> None:
        word = self.entry.get()
        success, msg = self.game.submit_word(word)
        self.entry.delete(0, tk.END)

        self.feedback_label.config(text=msg, fg="green" if success else "red")
        self.refresh_ui()

        if success and not self.game.remaining_words:
            messagebox.showinfo("Victory!", "Unbelievable! You found every single word!")

    def on_reset(self) -> None:
        if messagebox.askyesno("Reset Game", "Are you sure you want to clear your saved progress?"):
            self.game.reset_game()
            self.feedback_label.config(text="Game reset. Good luck!", fg="gray")
            self.refresh_ui()


if __name__ == "__main__":
    beewords = {
        "aisle": 5,
        "aisles": 6,
        "ales": 1,
        "aliases": 7,
        "allele": 6,
        "alleles": 7,
        "allies": 6,
        "ashes": 5,
        "ashiest": 7,
        "asses": 5,
        "assess": 6,
        "assesses": 8,
        "asset": 5,
        "assets": 6,
        "atheist": 7,
        "atheists": 8,
        "athlete": 7,
        "athletes": 8,
        "atlases": 7,
        "attest": 6,
        "attests": 7,
        "awes": 1,
        "awhile": 6,
        "ease": 1,
        "easel": 5,
        "easels": 6,
        "eases": 5,
        "easiest": 7,
        "east": 1,
        "eats": 1,
        "eels": 1,
        "elate": 5,
        "elates": 6,
        "elite": 5,
        "elites": 6,
        "elitist": 7,
        "elitists": 8,
        "ells": 1,
        "else": 1,
        "estate": 6,
        "estates": 7,
        "esthete": 7,
        "esthetes": 8,
        "ewes": 1,
        "hale": 1,
        "hales": 5,
        "halest": 6,
        "halite": 6,
        "hasheesh": 8,
        "hashes": 6,
        "hassle": 6,
        "hassles": 7,
        "haste": 5,
        "hastes": 6,
        "hastiest": 8,
        "hate": 1,
        "hates": 5,
        "heal": 1,
        "heals": 5,
        "health": 6,
        "healthiest": 10,
        "heat": 1,
        "heath": 5,
        "heaths": 6,
        "heats": 5,
        "heehaw": 6,
        "heehaws": 7,
        "heel": 1,
        "heelless": 8,
        "heels": 5,
        "heist": 5,
        "heists": 6,
        "hell": 1,
        "hellish": 7,
        "hesitate": 8,
        "hesitates": 9,
        "hews": 1,
        "hies": 1,
        "hilliest": 8,
        "hisses": 6,
        "ilea": 1,
        "isle": 1,
        "isles": 5,
        "islet": 5,
        "islets": 6,
        "lashes": 6,
        "lasses": 6,
        "lassie": 6,
        "lassies": 7,
        "late": 1,
        "latest": 6,
        "lathe": 5,
        "lathes": 6,
        "latte": 5,
        "lattes": 6,
        "lawless": 7,
        "leas": 1,
        "lease": 5,
        "leases": 6,
        "leash": 5,
        "leashes": 7,
        "least": 5,
        "leastwise": 9,
        "lees": 1,
        "leis": 1,
        "less": 1,
        "lessee": 6,
        "lessees": 7,
        "lest": 1,
        "lethal": 6,
        "lets": 1,
        "liaise": 6,
        "liaises": 7,
        "lies": 1,
        "lilies": 6,
        "lisle": 5,
        "listless": 8,
        "lite": 1,
        "lithe": 5,
        "lithest": 7,
        "little": 6,
        "littlest": 8,
        "sale": 1,
        "sales": 5,
        "sallies": 7,
        "saltest": 7,
        "saltiest": 8,
        "sashes": 6,
        "sasses": 6,
        "sassiest": 8,
        "sate": 1,
        "satellite": 9,
        "satellites": 10,
        "sates": 5,
        "satiate": 7,
        "satiates": 8,
        "seal": 1,
        "seals": 5,
        "seas": 1,
        "seashell": 8,
        "seashells": 9,
        "seat": 1,
        "seats": 5,
        "seawall": 7,
        "seawalls": 8,
        "sees": 1,
        "seesaw": 6,
        "seesaws": 7,
        "seethe": 6,
        "seethes": 7,
        "sell": 1,
        "sells": 5,
        "sets": 1,
        "settee": 6,
        "settees": 7,
        "settle": 6,
        "settles": 7,
        "sews": 1,
        "shale": 5,
        "sheath": 6,
        "sheathe": 7,
        "sheathes": 8,
        "sheaths": 7,
        "sheet": 5,
        "sheets": 6,
        "shell": 5,
        "shells": 6,
        "shes": 1,
        "shew": 1,
        "shews": 5,
        "shies": 5,
        "shiest": 6,
        "siesta": 6,
        "siestas": 7,
        "sillies": 7,
        "silliest": 8,
        "siltiest": 8,
        "sissies": 7,
        "sissiest": 8,
        "site": 1,
        "sites": 5,
        "slashes": 7,
        "slate": 5,
        "slates": 6,
        "sleet": 5,
        "sleets": 6,
        "slew": 1,
        "slews": 5,
        "sliest": 6,
        "stale": 5,
        "stales": 6,
        "stalest": 7,
        "stashes": 7,
        "state": 5,
        "stateless": 9,
        "stateliest": 10,
        "states": 6,
        "steal": 5,
        "steals": 6,
        "stealth": 7,
        "stealthiest": 11,
        "steel": 5,
        "steeliest": 9,
        "steels": 6,
        "stew": 1,
        "stews": 5,
        "sties": 5,
        "stile": 5,
        "stiles": 6,
        "stillest": 8,
        "swashes": 7,
        "swathe": 6,
        "swathes": 7,
        "sweat": 5,
        "sweatiest": 9,
        "sweats": 6,
        "sweet": 5,
        "sweetest": 8,
        "sweetie": 7,
        "sweeties": 8,
        "sweetish": 8,
        "sweets": 6,
        "swell": 5,
        "swells": 6,
        "swishes": 7,
        "tailless": 8,
        "tale": 1,
        "tales": 5,
        "tallest": 7,
        "tallies": 7,
        "tassel": 6,
        "tassels": 7,
        "taste": 5,
        "tasteless": 9,
        "tastes": 6,
        "tastiest": 8,
        "tattle": 6,
        "tattles": 7,
        "tattletale": 10,
        "tattletales": 11,
        "teal": 1,
        "teals": 5,
        "teas": 1,
        "tease": 5,
        "teases": 6,
        "teat": 1,
        "teats": 5,
        "tees": 1,
        "teeth": 5,
        "teethe": 6,
        "teethes": 7,
        "tell": 1,
        "tellies": 7,
        "tells": 5,
        "telltale": 8,
        "telltales": 9,
        "tessellate": 10,
        "tessellates": 11,
        "test": 1,
        "testes": 6,
        "testiest": 8,
        "testis": 6,
        "tests": 5,
        "thee": 1,
        "theist": 6,
        "theists": 7,
        "these": 5,
        "theses": 6,
        "thesis": 6,
        "theta": 5,
        "thetas": 6,
        "thew": 1,
        "thews": 5,
        "thistle": 7,
        "thistles": 8,
        "ties": 1,
        "tile": 1,
        "tiles": 5,
        "tithe": 5,
        "tithes": 6,
        "titillate": 9,
        "titillates": 10,
        "title": 5,
        "titles": 6,
        "tittle": 6,
        "tittles": 7,
        "tsetse": 6,
        "tsetses": 7,
        "tweet": 5,
        "tweets": 6,
        "twistiest": 9,
        "wale": 1,
        "wales": 5,
        "wallet": 6,
        "wallets": 7,
        "washes": 6,
        "waste": 5,
        "wastes": 6,
        "wattle": 6,
        "wattles": 7,
        "weal": 1,
        "weals": 5,
        "wealth": 6,
        "wealthiest": 17,  # pangram
        "weasel": 6,
        "weasels": 7,
        "wees": 1,
        "well": 1,
        "wells": 5,
        "welt": 1,
        "welts": 5,
        "west": 1,
        "wets": 1,
        "wettest": 7,
        "whale": 5,
        "whales": 6,
        "wheat": 5,
        "whee": 1,
        "wheel": 5,
        "wheelie": 7,
        "wheelies": 8,
        "wheels": 6,
        "whet": 1,
        "whets": 5,
        "whew": 1,
        "while": 5,
        "whiles": 6,
        "whistle": 7,
        "whistles": 8,
        "white": 5,
        "whites": 6,
        "whitest": 7,
        "whitetail": 9,
        "whitetails": 17,  # pangram
        "whitewall": 9,
        "whitewalls": 17,  # pangram
        "whitewash": 9,
        "whitewashes": 11,
        "whittle": 7,
        "whittles": 8,
        "wile": 1,
        "wiles": 5,
        "willies": 7,
        "wise": 1,
        "wises": 5,
        "wisest": 6,
        "wishes": 6,
        "witless": 7,
        "wittiest": 8,
    }

    beepanograms = {"wealthiest", "whitetails", "whitewalls"}

    game = WordGame(word_bank=beewords, pangrams=beepanograms)

    root = tk.Tk()
    app = WordGameGUI(root, game)
    root.mainloop()