"""
retriever.py

A minimal, dependency-free retriever: word-overlap TF-IDF + cosine similarity.

PLAIN-ENGLISH OVERVIEW (read this first if TF-IDF is new to you):

  The whole job of this file is: given a search query, find the desk notes
  that are MOST RELEVANT to it, and rank them.

  It does this in three steps, each explained in more detail below:

    1. Turn every note into a list of important words, weighted by how
       distinctive those words are (this is "TF-IDF").
    2. Turn the search query into that same kind of weighted list.
    3. Compare the query's list against every note's list and see which
       ones are most similar (this is "cosine similarity"), then return
       the best matches.

  This is NOT how a real production system would work internally (real
  systems use "embeddings" -- see PRODUCTION NOTE below) but the goal here
  is the same either way: turn text into numbers, then compare the numbers.

PRODUCTION NOTE:
Swap this module for a real vector store (pgvector, OpenSearch kNN, Pinecone,
etc.) with proper embeddings (e.g. text-embedding-3 or a Voyage/Cohere model).
The interface (`.search(query, top_k)`) is what matters and would stay the
same -- that's the point of building this as its own module rather than
inlining it in the agent: the agent shouldn't care how retrieval works
internally, only that it returns ranked, sourced chunks.

Implementing it from scratch here (rather than sklearn) is deliberate: it
makes the "hybrid retrieval" and "reranking" concepts concrete instead of
hiding them inside a library call, which is exactly what you want to be able
to explain field-by-field in an interview.
"""

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import List, Dict


def _tokenize(text: str) -> List[str]:
    """
    Breaks a sentence into a list of lowercase words, stripping out
    punctuation. This is the very first step of turning text into
    something we can do math on.

    Example: "XYZ Dec calls, 30-day vol!" -> ["xyz", "dec", "calls", "30", "day", "vol"]
    """
    return re.findall(r"[a-z0-9]+", text.lower())


class TfidfRetriever:
    def __init__(self, documents: List[Dict]):
        """
        Runs once, when the retriever is created: reads in all the desk
        notes and precomputes everything needed to search them quickly
        later. In a real system this "indexing" step is exactly what a
        vector database does for you in the background.

        documents: list of {"id": ..., "ticker": ..., "text": ...}
        """
        self.documents = documents

        # Break every note's text into words.
        self.doc_tokens = [_tokenize(d["text"]) for d in documents]

        # Count, across ALL notes, how many notes each word appears in.
        # This is what lets us tell "common, boring word" apart from
        # "rare, distinctive word" in the next step.
        self.doc_freq = self._build_doc_freq()

        # Convert every note into a weighted "fingerprint" (a TF-IDF vector).
        self.doc_vectors = [self._tfidf_vector(tokens) for tokens in self.doc_tokens]

    def _build_doc_freq(self) -> Counter:
        """
        Document frequency: for each word, how many different notes
        contain it at least once?

        Why this matters: a word like "the" or "quote" probably shows up
        in almost every note -- it tells you nothing about which note is
        relevant. A word like "restricted" or "escalation" probably shows
        up in only one or two -- it's a strong signal. This count is what
        lets the next step (IDF) tell the difference.
        """
        df = Counter()
        for tokens in self.doc_tokens:
            for term in set(tokens):  # set() so a repeated word in one note only counts once
                df[term] += 1
        return df

    def _tfidf_vector(self, tokens: List[str]) -> Dict[str, float]:
        """
        Converts a list of words into a "fingerprint": a dict of
        {word: importance_score}. This fingerprint is what actually gets
        compared between the query and each note.

        The score for each word is TF * IDF:

          TF  (term frequency)      = how many times the word appears in
                                       THIS text. Appearing more = more
                                       important to this text.

          IDF (inverse doc frequency) = how RARE the word is across ALL
                                       notes. Common words (low IDF) get
                                       pushed down; rare/distinctive words
                                       (high IDF) get boosted up.

        Multiplying them together means: a word only gets a high score if
        it's both frequent in this specific text AND rare/distinctive
        across the whole collection. That combination is what makes TF-IDF
        good at finding "what is this text actually about," rather than
        just "what words does it contain."
        """
        n_docs = len(self.documents)
        tf = Counter(tokens)
        vector = {}
        for term, count in tf.items():
            # +1's here are smoothing so we never divide by zero or take log(0).
            idf = math.log((n_docs + 1) / (self.doc_freq.get(term, 0) + 1)) + 1
            vector[term] = count * idf
        return vector

    @staticmethod
    def _cosine(v1: Dict[str, float], v2: Dict[str, float]) -> float:
        """
        Cosine similarity: a score from 0 to 1 for "how similar are these
        two fingerprints?" 1 means very similar, 0 means no overlap at all.

        Plain-English version of the math: think of each fingerprint as an
        arrow pointing in some direction (in a space with one dimension per
        word). Cosine similarity measures the ANGLE between two arrows --
        not their length, just the direction they point. Two texts that
        emphasize the same words point in a similar direction, even if one
        text is much longer than the other. That's the "dot product divided
        by the two lengths (norms)" formula below.
        """
        common = set(v1) & set(v2)  # only words that appear in BOTH matter to the score
        dot = sum(v1[t] * v2[t] for t in common)
        norm1 = math.sqrt(sum(v * v for v in v1.values()))
        norm2 = math.sqrt(sum(v * v for v in v2.values()))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot / (norm1 * norm2)

    def search(self, query: str, top_k: int = 3, ticker_filter: str = None) -> List[Dict]:
        """
        The actual "search" step, and the only method the rest of the
        agent calls. Puts the pieces above together:

          1. Turn the query into a fingerprint, the same way each note was.
          2. Compare that fingerprint against every note's fingerprint.
          3. Optionally throw out notes for the wrong ticker first (cheap
             filtering before the more expensive similarity comparison).
          4. Sort by score, return the top_k best matches.

        Returns ranked chunks WITH their similarity score attached (not
        just the text), so the agent can see how confident the match was --
        e.g. it could decide to ignore a "relevant" note if its score is
        too low, rather than blindly trusting whatever came back first.
        """
        query_vector = self._tfidf_vector(_tokenize(query))
        scored = []
        for doc, doc_vector in zip(self.documents, self.doc_vectors):
            if ticker_filter and doc.get("ticker") not in (ticker_filter, "GENERAL"):
                continue
            score = self._cosine(query_vector, doc_vector)
            scored.append({**doc, "score": round(score, 4)})
        scored.sort(key=lambda d: d["score"], reverse=True)
        return scored[:top_k]


def load_default_retriever() -> TfidfRetriever:
    """Convenience function: reads the mock desk-notes JSON file off disk
    and builds a ready-to-query retriever from it."""
    data_path = Path(__file__).parent / "data" / "trade_notes.json"
    with open(data_path) as f:
        documents = json.load(f)
    return TfidfRetriever(documents)


if __name__ == "__main__":
    retriever = load_default_retriever()
    results = retriever.search("XYZ Dec calls 30-day vol quoting convention", top_k=3, ticker_filter="XYZ")
    for r in results:
        print(f"[{r['score']}] {r['id']}: {r['text'][:80]}...")