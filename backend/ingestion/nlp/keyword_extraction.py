"""
Keyword extraction module using TF-IDF and RAKE algorithms.
"""
import logging
from typing import List, Tuple, Optional
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from rake_nltk import Rake

logger = logging.getLogger(__name__)


class KeywordExtractor:
    """
    Extract keywords from text using multiple algorithms.

    Supports:
    - RAKE (Rapid Automatic Keyword Extraction): Good for phrases
    - TF-IDF: Good for single terms and requires corpus
    """

    def __init__(self):
        # Initialize RAKE with default parameters
        self.rake = Rake()

        # TF-IDF vectorizer for corpus-based extraction
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=100,
            ngram_range=(1, 2),  # unigrams and bigrams
            stop_words='english',
            max_df=0.8,  # ignore terms that appear in >80% of documents
            min_df=2     # ignore terms that appear in <2 documents
        )

        # Corpus for TF-IDF (will be updated as memories are added)
        self.corpus: List[str] = []
        self.tfidf_fitted = False

    def extract_rake_keywords(self, text: str, top_n: int = 10) -> List[Tuple[str, float]]:
        """
        Extract keywords using RAKE algorithm.

        Args:
            text: Input text
            top_n: Number of top keywords to return

        Returns:
            List of (keyword, score) tuples sorted by score descending
        """
        try:
            self.rake.extract_keywords_from_text(text)
            ranked = self.rake.get_ranked_phrases_with_scores()

            # Return top N keywords
            return [(phrase, score) for score, phrase in ranked[:top_n]]

        except Exception as e:
            logger.error(f"Error in RAKE keyword extraction: {e}")
            return []

    def extract_tfidf_keywords(
        self,
        text: str,
        top_n: int = 10,
        update_corpus: bool = True
    ) -> List[Tuple[str, float]]:
        """
        Extract keywords using TF-IDF.

        Requires a corpus of documents for meaningful scores.

        Args:
            text: Input text
            top_n: Number of top keywords to return
            update_corpus: Whether to add this text to the corpus

        Returns:
            List of (keyword, score) tuples sorted by score descending
        """
        try:
            # Add to corpus if requested
            if update_corpus:
                self.corpus.append(text)

            # Need at least 2 documents for TF-IDF
            if len(self.corpus) < 2:
                logger.debug("TF-IDF requires at least 2 documents in corpus")
                return []

            # Fit or update vectorizer
            try:
                tfidf_matrix = self.tfidf_vectorizer.fit_transform(self.corpus)
                self.tfidf_fitted = True
            except Exception as e:
                logger.error(f"Error fitting TF-IDF vectorizer: {e}")
                return []

            # Get the vector for the current text (last in corpus if just added)
            if update_corpus:
                text_vector = tfidf_matrix[-1]
            else:
                text_vector = self.tfidf_vectorizer.transform([text])[0]

            # Get feature names and scores
            feature_names = self.tfidf_vectorizer.get_feature_names_out()
            scores = text_vector.toarray()[0]

            # Get top keywords
            top_indices = np.argsort(scores)[::-1][:top_n]
            keywords = [(feature_names[i], scores[i]) for i in top_indices if scores[i] > 0]

            return keywords

        except Exception as e:
            logger.error(f"Error in TF-IDF keyword extraction: {e}")
            return []

    def extract_keywords(
        self,
        text: str,
        top_n: int = 10,
        use_rake: bool = True,
        use_tfidf: bool = True
    ) -> List[str]:
        """
        Extract keywords using both RAKE and TF-IDF, then merge results.

        Args:
            text: Input text
            top_n: Total number of keywords to return
            use_rake: Whether to use RAKE
            use_tfidf: Whether to use TF-IDF

        Returns:
            List of top keywords (deduplicated and ranked)
        """
        if not text or not text.strip():
            return []

        all_keywords = []

        # Extract with RAKE
        if use_rake:
            rake_keywords = self.extract_rake_keywords(text, top_n=top_n * 2)
            all_keywords.extend([(kw.lower(), score) for kw, score in rake_keywords])

        # Extract with TF-IDF (if corpus is large enough)
        if use_tfidf and self.tfidf_fitted:
            tfidf_keywords = self.extract_tfidf_keywords(text, top_n=top_n * 2, update_corpus=False)
            all_keywords.extend([(kw.lower(), score) for kw, score in tfidf_keywords])

        # If no TF-IDF keywords and RAKE was disabled, fall back to simple frequency
        if not all_keywords:
            words = text.lower().split()
            word_freq = Counter(words)
            all_keywords = [(word, count) for word, count in word_freq.most_common(top_n)]

        # Merge and deduplicate by summing scores
        keyword_scores = {}
        for kw, score in all_keywords:
            keyword_scores[kw] = keyword_scores.get(kw, 0) + score

        # Sort by score and return top N
        sorted_keywords = sorted(keyword_scores.items(), key=lambda x: x[1], reverse=True)
        return [kw for kw, _ in sorted_keywords[:top_n]]

    def update_corpus(self, texts: List[str]):
        """
        Update the TF-IDF corpus with new documents.

        Args:
            texts: List of text documents to add
        """
        self.corpus.extend(texts)
        if len(self.corpus) >= 2:
            try:
                self.tfidf_vectorizer.fit(self.corpus)
                self.tfidf_fitted = True
                logger.info(f"TF-IDF corpus updated with {len(texts)} documents. Total: {len(self.corpus)}")
            except Exception as e:
                logger.error(f"Error updating TF-IDF corpus: {e}")

    def reset_corpus(self):
        """Reset the TF-IDF corpus."""
        self.corpus = []
        self.tfidf_fitted = False


# Global extractor instance
_extractor: Optional[KeywordExtractor] = None


def get_keyword_extractor() -> KeywordExtractor:
    """Get or create the global keyword extractor instance."""
    global _extractor
    if _extractor is None:
        _extractor = KeywordExtractor()
    return _extractor
