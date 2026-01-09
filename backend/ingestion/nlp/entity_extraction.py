"""
Named Entity Recognition (NER) module using spaCy.
"""
import logging
from typing import List, Dict, Optional
from backend.ingestion.models.model_config import get_model_loader

logger = logging.getLogger(__name__)


class Entity:
    """Represents a named entity extracted from text."""

    def __init__(self, text: str, label: str, start: int, end: int):
        self.text = text
        self.label = label
        self.start = start
        self.end = end

    def to_dict(self) -> Dict[str, any]:
        """Convert entity to dictionary representation."""
        return {
            "text": self.text,
            "type": self.label,
            "start": self.start,
            "end": self.end
        }

    def __repr__(self):
        return f"Entity(text='{self.text}', label='{self.label}', start={self.start}, end={self.end})"


class EntityExtractor:
    """
    Extract named entities from text using spaCy NER.

    Supports standard spaCy entity types:
    - PERSON: People, including fictional
    - ORG: Companies, agencies, institutions
    - GPE: Countries, cities, states
    - LOC: Non-GPE locations, mountain ranges, bodies of water
    - DATE: Absolute or relative dates or periods
    - TIME: Times smaller than a day
    - MONEY: Monetary values, including unit
    - PERCENT: Percentage, including "%"
    - PRODUCT: Objects, vehicles, foods, etc.
    - EVENT: Named hurricanes, battles, wars, sports events, etc.
    - WORK_OF_ART: Titles of books, songs, etc.
    - LAW: Named documents made into laws
    - LANGUAGE: Any named language
    """

    # Entity types we care about for Memory Jar
    RELEVANT_ENTITY_TYPES = {
        'PERSON', 'ORG', 'GPE', 'LOC', 'DATE', 'TIME',
        'PRODUCT', 'EVENT', 'WORK_OF_ART', 'LANGUAGE'
    }

    def __init__(self):
        self.nlp = None

    def _ensure_model_loaded(self):
        """Lazy load spaCy model."""
        if self.nlp is None:
            loader = get_model_loader()
            self.nlp = loader.get_spacy_nlp()

    def extract_entities(
        self,
        text: str,
        filter_types: Optional[set] = None
    ) -> List[Entity]:
        """
        Extract named entities from text.

        Args:
            text: Input text
            filter_types: Set of entity types to include (if None, use RELEVANT_ENTITY_TYPES)

        Returns:
            List of Entity objects
        """
        if not text or not text.strip():
            return []

        try:
            self._ensure_model_loaded()

            # Process text with spaCy
            doc = self.nlp(text)

            # Filter entity types
            types_to_include = filter_types if filter_types is not None else self.RELEVANT_ENTITY_TYPES

            # Extract entities
            entities = []
            for ent in doc.ents:
                if ent.label_ in types_to_include:
                    entity = Entity(
                        text=ent.text,
                        label=ent.label_,
                        start=ent.start_char,
                        end=ent.end_char
                    )
                    entities.append(entity)

            logger.debug(f"Extracted {len(entities)} entities from text")
            return entities

        except Exception as e:
            logger.error(f"Error in entity extraction: {e}")
            return []

    def extract_entities_dict(
        self,
        text: str,
        filter_types: Optional[set] = None
    ) -> List[Dict[str, any]]:
        """
        Extract entities and return as list of dictionaries.

        Args:
            text: Input text
            filter_types: Set of entity types to include

        Returns:
            List of entity dictionaries
        """
        entities = self.extract_entities(text, filter_types)
        return [entity.to_dict() for entity in entities]

    def extract_entities_by_type(
        self,
        text: str,
        filter_types: Optional[set] = None
    ) -> Dict[str, List[str]]:
        """
        Extract entities grouped by type.

        Args:
            text: Input text
            filter_types: Set of entity types to include

        Returns:
            Dictionary mapping entity type to list of entity texts
        """
        entities = self.extract_entities(text, filter_types)

        entities_by_type = {}
        for entity in entities:
            if entity.label not in entities_by_type:
                entities_by_type[entity.label] = []
            # Deduplicate within same type
            if entity.text not in entities_by_type[entity.label]:
                entities_by_type[entity.label].append(entity.text)

        return entities_by_type

    def get_entity_mentions(self, text: str, entity_text: str) -> List[Dict[str, int]]:
        """
        Find all mentions of a specific entity in text.

        Args:
            text: Input text
            entity_text: Entity text to find

        Returns:
            List of dictionaries with 'start' and 'end' positions
        """
        if not text or not entity_text:
            return []

        try:
            self._ensure_model_loaded()
            doc = self.nlp(text)

            mentions = []
            for ent in doc.ents:
                if ent.text.lower() == entity_text.lower():
                    mentions.append({
                        'start': ent.start_char,
                        'end': ent.end_char,
                        'type': ent.label_
                    })

            return mentions

        except Exception as e:
            logger.error(f"Error finding entity mentions: {e}")
            return []


# Global extractor instance
_extractor: Optional[EntityExtractor] = None


def get_entity_extractor() -> EntityExtractor:
    """Get or create the global entity extractor instance."""
    global _extractor
    if _extractor is None:
        _extractor = EntityExtractor()
    return _extractor
