"""
Topic modeling module using LDA (Latent Dirichlet Allocation).

This is a batch process that runs on the entire corpus of memories
to discover latent topics. It's not run per-memory due to computational cost.
"""
import logging
from typing import List, Dict, Tuple, Optional
import numpy as np
from gensim import corpora
from gensim.models import LdaModel
from gensim.parsing.preprocessing import STOPWORDS
from gensim.utils import simple_preprocess

logger = logging.getLogger(__name__)


class TopicModeler:
    """
    Discover latent topics in a corpus of memories using LDA.

    This is designed for batch processing, not real-time per-memory analysis.
    """

    def __init__(
        self,
        num_topics: int = 10,
        passes: int = 10,
        iterations: int = 100,
        random_state: int = 42
    ):
        """
        Initialize topic modeler.

        Args:
            num_topics: Number of topics to discover
            passes: Number of passes through the corpus during training
            iterations: Number of iterations for convergence
            random_state: Random seed for reproducibility
        """
        self.num_topics = num_topics
        self.passes = passes
        self.iterations = iterations
        self.random_state = random_state

        self.dictionary = None
        self.lda_model = None
        self.corpus = None

    def preprocess_text(self, text: str) -> List[str]:
        """
        Preprocess text for topic modeling.

        Args:
            text: Raw text

        Returns:
            List of tokens (words)
        """
        # Tokenize and remove stopwords
        tokens = simple_preprocess(text, deacc=True)
        tokens = [token for token in tokens if token not in STOPWORDS and len(token) > 3]
        return tokens

    def train(self, texts: List[str], min_word_count: int = 2) -> bool:
        """
        Train LDA model on a corpus of texts.

        Args:
            texts: List of text documents (memories)
            min_word_count: Minimum word count for a document to be included

        Returns:
            True if training succeeded, False otherwise
        """
        if len(texts) < self.num_topics:
            logger.warning(
                f"Corpus too small for topic modeling: {len(texts)} documents, "
                f"need at least {self.num_topics}"
            )
            return False

        try:
            logger.info(f"Training LDA model on {len(texts)} documents...")

            # Preprocess all texts
            processed_docs = [self.preprocess_text(text) for text in texts]

            # Filter out documents with too few words
            processed_docs = [doc for doc in processed_docs if len(doc) >= min_word_count]

            if len(processed_docs) < self.num_topics:
                logger.warning(f"Too few valid documents after preprocessing: {len(processed_docs)}")
                return False

            # Create dictionary
            self.dictionary = corpora.Dictionary(processed_docs)

            # Filter extremes (words that appear in <2 docs or >50% of docs)
            self.dictionary.filter_extremes(no_below=2, no_above=0.5)

            # Create corpus (bag of words)
            self.corpus = [self.dictionary.doc2bow(doc) for doc in processed_docs]

            # Train LDA model
            self.lda_model = LdaModel(
                corpus=self.corpus,
                id2word=self.dictionary,
                num_topics=self.num_topics,
                random_state=self.random_state,
                passes=self.passes,
                iterations=self.iterations,
                alpha='auto',  # Learn document-topic distribution
                eta='auto',    # Learn topic-word distribution
                per_word_topics=True
            )

            logger.info(f"LDA model trained successfully with {self.num_topics} topics")
            return True

        except Exception as e:
            logger.error(f"Error training LDA model: {e}", exc_info=True)
            return False

    def get_topics(self, num_words: int = 10) -> List[Tuple[int, List[Tuple[str, float]]]]:
        """
        Get the discovered topics with their top words.

        Args:
            num_words: Number of top words to return per topic

        Returns:
            List of (topic_id, [(word, probability)]) tuples
        """
        if self.lda_model is None:
            logger.warning("LDA model not trained yet")
            return []

        topics = []
        for topic_id in range(self.num_topics):
            topic_words = self.lda_model.show_topic(topic_id, topn=num_words)
            topics.append((topic_id, topic_words))

        return topics

    def get_topic_labels(self, num_words: int = 3) -> Dict[int, str]:
        """
        Get human-readable labels for topics.

        Args:
            num_words: Number of words to use in label

        Returns:
            Dictionary mapping topic_id to label string
        """
        topics = self.get_topics(num_words=num_words)

        labels = {}
        for topic_id, words in topics:
            # Create label from top words
            top_words = [word for word, _ in words[:num_words]]
            label = ", ".join(top_words)
            labels[topic_id] = label

        return labels

    def assign_topics(
        self,
        text: str,
        threshold: float = 0.1
    ) -> List[Tuple[int, float]]:
        """
        Assign topics to a single document.

        Args:
            text: Document text
            threshold: Minimum probability to include a topic

        Returns:
            List of (topic_id, probability) tuples for topics above threshold
        """
        if self.lda_model is None or self.dictionary is None:
            logger.warning("LDA model not trained yet")
            return []

        try:
            # Preprocess
            tokens = self.preprocess_text(text)
            if not tokens:
                return []

            # Convert to bag of words
            bow = self.dictionary.doc2bow(tokens)

            # Get topic distribution
            topic_dist = self.lda_model.get_document_topics(bow, minimum_probability=threshold)

            return list(topic_dist)

        except Exception as e:
            logger.error(f"Error assigning topics: {e}")
            return []

    def assign_topics_batch(
        self,
        texts: List[str],
        threshold: float = 0.1
    ) -> List[List[Tuple[int, float]]]:
        """
        Assign topics to multiple documents.

        Args:
            texts: List of document texts
            threshold: Minimum probability to include a topic

        Returns:
            List of topic assignments (same order as input)
        """
        if self.lda_model is None:
            logger.warning("LDA model not trained yet")
            return [[] for _ in texts]

        results = []
        for text in texts:
            topics = self.assign_topics(text, threshold=threshold)
            results.append(topics)

        return results

    def get_topic_assignments_with_labels(
        self,
        text: str,
        threshold: float = 0.1
    ) -> List[Dict[str, any]]:
        """
        Get topic assignments with human-readable labels.

        Args:
            text: Document text
            threshold: Minimum probability to include a topic

        Returns:
            List of dicts with 'topic_id', 'probability', and 'label'
        """
        topics = self.assign_topics(text, threshold=threshold)
        labels = self.get_topic_labels()

        results = []
        for topic_id, prob in topics:
            results.append({
                'topic_id': topic_id,
                'probability': prob,
                'label': labels.get(topic_id, f"Topic {topic_id}")
            })

        return results


# Global modeler instance
_modeler: Optional[TopicModeler] = None


def get_topic_modeler(num_topics: int = 10) -> TopicModeler:
    """
    Get or create the global topic modeler instance.

    Args:
        num_topics: Number of topics (only used on first creation)

    Returns:
        TopicModeler instance
    """
    global _modeler
    if _modeler is None:
        _modeler = TopicModeler(num_topics=num_topics)
    return _modeler


def reset_topic_modeler():
    """Reset the global topic modeler (for testing or retraining)."""
    global _modeler
    _modeler = None
