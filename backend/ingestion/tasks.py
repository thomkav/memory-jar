"""
Celery tasks for asynchronous NLP processing.
"""
import logging
from typing import Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .celery_config import celery_app
from .nlp.pipeline import get_nlp_pipeline

logger = logging.getLogger(__name__)


class NLPProcessingError(Exception):
    """Raised when NLP processing fails."""
    pass


class RetryableNLPError(Exception):
    """Raised when NLP processing fails but should be retried."""
    pass


@celery_app.task(
    name='ingestion.tasks.process_memory_nlp',
    bind=True,
    max_retries=3,
    default_retry_delay=60  # Retry after 60 seconds
)
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    retry=retry_if_exception_type(RetryableNLPError)
)
def process_memory_nlp(
    self,
    memory_id: str,
    text: str,
    skip_layers: Optional[list] = None
) -> Dict[str, Any]:
    """
    Process a memory through the NLP pipeline asynchronously.

    This task runs in the background after a memory is created,
    allowing the user to get immediate feedback while expensive
    NLP operations complete asynchronously.

    Args:
        memory_id: UUID of the memory being processed
        text: Raw text to process
        skip_layers: Optional list of layers to skip

    Returns:
        Dictionary with NLP results and metadata

    Raises:
        RetryableNLPError: If processing fails but should be retried
        NLPProcessingError: If processing fails permanently
    """
    try:
        logger.info(f"Starting NLP processing for memory {memory_id}")

        # Get the NLP pipeline
        pipeline = get_nlp_pipeline()

        # Process the text
        result = pipeline.process(text, skip_layers=skip_layers)

        # Check for critical errors
        if result.embedding is None:
            # Embedding is critical - retry
            error_msg = f"Embedding generation failed for memory {memory_id}"
            logger.warning(error_msg)
            raise RetryableNLPError(error_msg)

        # Prepare result dictionary
        result_dict = {
            'memory_id': memory_id,
            'success': True,
            'word_count': result.word_count,
            'keywords': result.keywords,
            'entities': result.entities,
            'embedding': result.embedding.tolist() if result.embedding is not None else None,
            'sentiment': result.sentiment,
            'sentiment_label': result.sentiment_label,
            'processing_time_ms': result.processing_time_ms,
            'errors': result.processing_errors
        }

        logger.info(
            f"NLP processing complete for memory {memory_id} "
            f"({result.processing_time_ms:.2f}ms, {len(result.processing_errors)} errors)"
        )

        return result_dict

    except RetryableNLPError:
        # Re-raise to trigger retry
        raise

    except Exception as e:
        error_msg = f"NLP processing failed for memory {memory_id}: {e}"
        logger.error(error_msg, exc_info=True)

        # Retry if this is a known transient error
        if _is_transient_error(e):
            try:
                # Retry using Celery's retry mechanism
                raise self.retry(exc=e, countdown=60)
            except self.MaxRetriesExceededError:
                logger.error(f"Max retries exceeded for memory {memory_id}")
                raise NLPProcessingError(f"Max retries exceeded: {e}")
        else:
            # Permanent failure
            raise NLPProcessingError(error_msg)


def _is_transient_error(error: Exception) -> bool:
    """
    Determine if an error is transient and should be retried.

    Args:
        error: Exception that occurred

    Returns:
        True if the error is likely transient
    """
    # Model loading errors
    if "model" in str(error).lower() and "load" in str(error).lower():
        return True

    # Network errors (for downloading models)
    if any(keyword in str(error).lower() for keyword in ['connection', 'timeout', 'network']):
        return True

    # CUDA/GPU errors (fall back to CPU)
    if "cuda" in str(error).lower() or "gpu" in str(error).lower():
        return True

    # Memory errors (might be transient)
    if "memory" in str(error).lower() and "out of" in str(error).lower():
        return True

    return False


@celery_app.task(name='ingestion.tasks.process_batch_nlp')
def process_batch_nlp(
    memory_data: list[Dict[str, str]],
    skip_layers: Optional[list] = None
) -> Dict[str, Any]:
    """
    Process multiple memories through NLP pipeline in batch.

    More efficient for bulk operations.

    Args:
        memory_data: List of dicts with 'id' and 'text' keys
        skip_layers: Optional list of layers to skip

    Returns:
        Dictionary with batch processing results
    """
    try:
        logger.info(f"Starting batch NLP processing for {len(memory_data)} memories")

        pipeline = get_nlp_pipeline()
        results = []
        errors = []

        for item in memory_data:
            memory_id = item['id']
            text = item['text']

            try:
                result = pipeline.process(text, skip_layers=skip_layers)
                results.append({
                    'memory_id': memory_id,
                    'success': True,
                    'word_count': result.word_count,
                    'keywords': result.keywords,
                    'entities': result.entities,
                    'embedding': result.embedding.tolist() if result.embedding is not None else None,
                    'sentiment': result.sentiment,
                    'sentiment_label': result.sentiment_label,
                })
            except Exception as e:
                error_msg = f"Failed to process memory {memory_id}: {e}"
                logger.error(error_msg)
                errors.append({
                    'memory_id': memory_id,
                    'error': str(e)
                })

        logger.info(f"Batch processing complete: {len(results)} succeeded, {len(errors)} failed")

        return {
            'success': True,
            'total': len(memory_data),
            'succeeded': len(results),
            'failed': len(errors),
            'results': results,
            'errors': errors
        }

    except Exception as e:
        logger.error(f"Batch NLP processing failed: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


@celery_app.task(name='ingestion.tasks.health_check')
def health_check() -> Dict[str, Any]:
    """
    Health check task to verify Celery workers are running.

    Returns:
        Dictionary with health status
    """
    try:
        # Try to load a model as a health check
        pipeline = get_nlp_pipeline()

        return {
            'status': 'healthy',
            'message': 'NLP pipeline is ready'
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            'status': 'unhealthy',
            'error': str(e)
        }
