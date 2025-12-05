import re
from collections import defaultdict, Counter
import sys

class NgramCharacterModel:
    def __init__(self, corpus, n=2):
        """
        Initializes the model with the given corpus and n-gram size.
        The corpus can be a string or an iterable of words.
        """
        self.n = n
        self.ngram_counts = defaultdict(Counter)  # Maps context -> Counter of next characters.
        self.vocab = set()  # Set of characters seen as next tokens (including the end marker '$').
        self.words = set()  # Unique words from the corpus.
        self._train(corpus)
    
    def _train(self, corpus):
        """
        Train the language model on the given corpus input.
        For each word, we pad it with (n-1) start tokens '^' and a trailing '$' as the end token.
        Then we count all n-grams (context, next character) pairs.
        """
        # If corpus is a string, split into words; otherwise assume it's an iterable of words.
        if isinstance(corpus, str):
            corpus = corpus.split()
        
        start_pad = '^' * (self.n - 1)
        for word in corpus:
            self.words.add(word)
            padded_word = start_pad + word + '$'
            # Slide through the padded word to extract n-grams.
            for i in range(len(padded_word) - self.n + 1):
                context = padded_word[i:i+self.n-1]
                next_char = padded_word[i+self.n-1]
                self.ngram_counts[context][next_char] += 1
                self.vocab.add(next_char)
    
    def _word_probability(self, word):
        """
        Calculates the probability of the word based on the n-gram model
        using Laplace (add-one) smoothing.
        The probability is computed as:
        
            P(word) = ∏ ( count(context, char) + 1 ) / ( total(context) + V )
        
        where V is the size of the vocabulary.
        """
        prob = 1.0
        start_pad = '^' * (self.n - 1)
        padded_word = start_pad + word + '$'
        V = len(self.vocab)
        
        for i in range(len(padded_word) - self.n + 1):
            context = padded_word[i:i+self.n-1]
            char = padded_word[i+self.n-1]
            count = self.ngram_counts[context][char] if context in self.ngram_counts else 0
            total = sum(self.ngram_counts[context].values()) if context in self.ngram_counts else 0
            prob *= (count + 1) / (total + V)
        
        return prob

    def _generate_word(self, prefix):
        """
        Given a prefix, generate the most probable word that it completes to.
        The generation is performed by repeatedly choosing the most likely next character
        (according to the Laplace-smoothed probabilities) until the end-of-word marker '$' is reached.
        """
        # If prefix is too short to have a full context, pad it on the left.
        if len(prefix) < self.n - 1:
            context = '^' * (self.n - 1 - len(prefix)) + prefix
            word = prefix
        else:
            context = prefix[-(self.n - 1):]
            word = prefix
        
        while True:
            total = sum(self.ngram_counts[context].values()) if context in self.ngram_counts else 0
            V = len(self.vocab)
            best_char = None
            best_prob = 0.0
            # Iterate over all possible characters in the vocabulary to pick the best one.
            for char in self.vocab:
                count = self.ngram_counts[context][char] if context in self.ngram_counts else 0
                char_prob = (count + 1) / (total + V)
                if char_prob > best_prob:
                    best_prob = char_prob
                    best_char = char
            # If the best character is the end-of-word marker, stop generation.
            if best_char == '$' or best_char is None:
                break
            word += best_char
            # Update the context to the last (n-1) characters of the current word.
            context = word[-(self.n - 1):] if self.n > 1 else ''
        return word
    
    def predict_top_words(self, prefix, top_k=10):
        """
        Given a prefix, return the top_k most probable words (from the corpus)
        that complete that prefix. The probability of each candidate word is computed
        by the n-gram model with Laplace smoothing.
        """
        # Filter out the words that start with the given prefix.
        candidates = [w for w in self.words if w.startswith(prefix)]
        if not candidates:
            return []
        
        # Compute probabilities for each candidate word.
        word_probs = [(w, self._word_probability(w)) for w in candidates]
        # Sort the words in descending order of probability.
        word_probs.sort(key=lambda x: x[1], reverse=True)
        # Return only the words (up to top_k).
        return [w for w, p in word_probs[:top_k]]
