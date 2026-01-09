/**
 * Memory Jar - Main Frontend Application
 * Minimalist interface with peripheral memory encounters
 */

// ============================================================================
// DOM Elements
// ============================================================================

const memoryInput = document.getElementById('memory-input');
const submitBtn = document.getElementById('submit-btn');
const memoriesContainer = document.getElementById('memories-container');
const modal = document.getElementById('full-memory-modal');
const closeModalBtn = document.querySelector('.close');
const feedbackEl = document.getElementById('feedback');
const commentInput = document.getElementById('comment-input');
const addCommentBtn = document.getElementById('add-comment-btn');
const tagInput = document.getElementById('tag-input');
const addTagBtn = document.getElementById('add-tag-btn');

// ============================================================================
// Application State
// ============================================================================

const state = {
    isSubmitting: false,
    surfacedMemories: [],
    visibleSnippets: [],
    maxVisibleSnippets: 5,
    pollingInterval: 5000, // 5 seconds
    snippetDisplayDuration: 12500, // 10-15s average = 12.5s
    currentMemoryInModal: null,
    pollingTimer: null,
    rotationTimer: null,
    snippetTimers: new Map(), // Track fade-out timers for each snippet
};

// Positioning zones for memory snippets (peripheral vision)
const ZONES = [
    'top-left',
    'top-right',
    'middle-left',
    'middle-right',
    'bottom-left',
    'bottom-right',
];

// ============================================================================
// Initialization
// ============================================================================

/**
 * Initialize the application
 */
async function init() {
    console.log('Initializing Memory Jar...');

    // Auto-focus input
    memoryInput.focus();

    // Set up event listeners
    setupEventListeners();

    // Check backend health (non-blocking)
    checkBackendHealth();

    // Start memory polling immediately (for demo mode with preloaded data)
    startMemoryPolling();

    console.log('Memory Jar initialized.');
}

/**
 * Set up all event listeners
 */
function setupEventListeners() {
    // Submit button
    submitBtn.addEventListener('click', handleSubmit);

    // Enter key to submit (allow Shift+Enter for new line)
    memoryInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit();
        }
    });

    // Modal close handlers
    closeModalBtn.addEventListener('click', hideModal);
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            hideModal();
        }
    });

    // Escape key to close modal
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && modal.classList.contains('visible')) {
            hideModal();
        }
    });

    // Comment and tag interactions
    addCommentBtn.addEventListener('click', handleAddComment);
    commentInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleAddComment();
        }
    });

    addTagBtn.addEventListener('click', handleAddTag);
    tagInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            handleAddTag();
        }
    });
}

/**
 * Check backend health status
 */
async function checkBackendHealth() {
    try {
        const health = await api.healthCheck();
        console.log('Backend health:', health);
    } catch (error) {
        console.warn('Backend not available:', error.message);
        // Don't show error to user yet - will show when they try to submit
    }
}

// ============================================================================
// Memory Submission
// ============================================================================

/**
 * Handle memory submission
 */
async function handleSubmit() {
    const text = memoryInput.value.trim();

    // Validation
    if (!text) {
        showFeedback('Please enter some text', 'error');
        return;
    }

    if (state.isSubmitting) {
        return;
    }

    try {
        state.isSubmitting = true;
        setLoadingState(true);

        // Create memory
        const result = await api.createMemory(text);
        console.log('Memory created:', result);

        // Clear input
        memoryInput.value = '';
        memoryInput.focus();

        // Show success feedback
        showFeedback('Memory added to jar', 'success');

        // Start polling if not already started
        if (!state.pollingTimer) {
            startMemoryPolling();
        }

        // Refresh surfaced memories immediately
        await refreshSurfacedMemories();
    } catch (error) {
        console.error('Failed to create memory:', error);
        showFeedback('Failed to add memory. Backend may not be ready.', 'error');
    } finally {
        state.isSubmitting = false;
        setLoadingState(false);
    }
}

/**
 * Set loading state on submit button
 */
function setLoadingState(loading) {
    submitBtn.disabled = loading;
    if (loading) {
        submitBtn.classList.add('loading');
    } else {
        submitBtn.classList.remove('loading');
    }
}

/**
 * Show feedback message
 */
function showFeedback(message, type = 'success') {
    feedbackEl.textContent = message;
    feedbackEl.className = `feedback ${type} visible`;

    // Auto-hide after 3 seconds
    setTimeout(() => {
        feedbackEl.classList.remove('visible');
    }, 3000);
}

// ============================================================================
// Memory Surfacing and Display
// ============================================================================

/**
 * Start polling for surfaced memories
 */
function startMemoryPolling() {
    console.log('Starting memory polling...');

    // Initial fetch
    refreshSurfacedMemories();

    // Poll every N seconds
    state.pollingTimer = setInterval(() => {
        refreshSurfacedMemories();
    }, state.pollingInterval);
}

/**
 * Stop polling
 */
function stopMemoryPolling() {
    if (state.pollingTimer) {
        clearInterval(state.pollingTimer);
        state.pollingTimer = null;
    }
}

/**
 * Refresh surfaced memories from backend
 */
async function refreshSurfacedMemories() {
    try {
        const memories = await api.surfaceMemories({
            depth: 0.8,  // Increased from 0.3 to surface more memories
            count: 10, // Get more than we'll show for rotation
        });

        state.surfacedMemories = memories;
        console.log(`Surfaced ${memories.length} memories`);

        // Update visible snippets with smooth rotation
        updateVisibleSnippets();
    } catch (error) {
        console.error('Failed to surface memories:', error);
        // Don't show user error - this is background polling
    }
}

/**
 * Update which snippets are visible
 * Implements rotation through retrieval set
 */
function updateVisibleSnippets() {
    if (state.surfacedMemories.length === 0) {
        return;
    }

    // Select which memories to show (limit to maxVisibleSnippets)
    const memoriesToShow = selectMemoriesForDisplay(
        state.surfacedMemories,
        state.maxVisibleSnippets
    );

    // Get currently visible memory IDs
    const currentIds = state.visibleSnippets.map(s => s.id);
    const newIds = memoriesToShow.map(m => m.id);

    // Find which snippets to remove and which to add
    const toRemove = currentIds.filter(id => !newIds.includes(id));
    const toAdd = memoriesToShow.filter(m => !currentIds.includes(m.id));

    // Fade out removed snippets
    toRemove.forEach(id => {
        fadeOutSnippet(id);
    });

    // Fade in new snippets
    toAdd.forEach((memory, index) => {
        // Stagger the fade-ins slightly for organic feel
        setTimeout(() => {
            fadeInSnippet(memory);
        }, index * 200);
    });

    // Update state
    state.visibleSnippets = memoriesToShow;
}

/**
 * Select memories for display with probabilistic rotation
 */
function selectMemoriesForDisplay(memories, maxCount) {
    if (memories.length <= maxCount) {
        return memories;
    }

    // Probabilistic selection weighted by retrieval score
    // For now, just rotate through them semi-randomly
    const shuffled = [...memories].sort(() => Math.random() - 0.5);
    return shuffled.slice(0, maxCount);
}

/**
 * Fade in a memory snippet
 */
function fadeInSnippet(memory) {
    const snippet = createMemorySnippet(memory);
    memoriesContainer.appendChild(snippet);

    // Trigger fade-in animation
    setTimeout(() => {
        snippet.classList.add('visible');
    }, 50);

    // Schedule fade-out after display duration
    const fadeOutDelay = state.snippetDisplayDuration + Math.random() * 2500 - 1250; // ±1.25s variance
    const timerId = setTimeout(() => {
        fadeOutSnippet(memory.id);
    }, fadeOutDelay);

    state.snippetTimers.set(memory.id, timerId);
}

/**
 * Fade out a memory snippet
 */
function fadeOutSnippet(memoryId) {
    const snippet = memoriesContainer.querySelector(`[data-memory-id="${memoryId}"]`);
    if (!snippet) return;

    // Clear any pending fade-out timer
    if (state.snippetTimers.has(memoryId)) {
        clearTimeout(state.snippetTimers.get(memoryId));
        state.snippetTimers.delete(memoryId);
    }

    // Trigger fade-out
    snippet.classList.remove('visible');
    snippet.classList.add('fading-out');

    // Remove from DOM after animation completes
    setTimeout(() => {
        snippet.remove();
    }, 1000); // Match CSS transition duration
}

/**
 * Create a memory snippet element
 */
function createMemorySnippet(memory) {
    const snippet = document.createElement('div');
    snippet.className = 'memory-snippet';
    snippet.setAttribute('data-memory-id', memory.id);

    // Assign zone for positioning
    const zone = assignZone();
    snippet.setAttribute('data-zone', zone);

    // Extract first 20 words
    const words = memory.raw_text.split(/\s+/).slice(0, 20).join(' ');
    const text = words + (memory.raw_text.split(/\s+/).length > 20 ? '...' : '');

    snippet.innerHTML = `<div class="memory-text">${escapeHtml(text)}</div>`;

    // Click to view full memory
    snippet.addEventListener('click', () => showFullMemory(memory));

    return snippet;
}

/**
 * Assign a positioning zone for a snippet
 * Tries to distribute evenly across zones
 */
function assignZone() {
    // Count current snippets per zone
    const zoneCounts = {};
    ZONES.forEach(zone => {
        zoneCounts[zone] = 0;
    });

    const existingSnippets = memoriesContainer.querySelectorAll('.memory-snippet');
    existingSnippets.forEach(snippet => {
        const zone = snippet.getAttribute('data-zone');
        if (zone && zoneCounts[zone] !== undefined) {
            zoneCounts[zone]++;
        }
    });

    // Find zone with least snippets
    let minZone = ZONES[0];
    let minCount = zoneCounts[ZONES[0]];
    ZONES.forEach(zone => {
        if (zoneCounts[zone] < minCount) {
            minZone = zone;
            minCount = zoneCounts[zone];
        }
    });

    return minZone;
}

// ============================================================================
// Full Memory Modal
// ============================================================================

/**
 * Show full memory in modal
 */
async function showFullMemory(memory) {
    state.currentMemoryInModal = memory;

    // Record interaction with backend
    try {
        await api.recordInteraction(memory.id, 'view');
    } catch (error) {
        console.warn('Failed to record interaction:', error);
    }

    // Render memory details
    renderMemoryDetails(memory);

    // Show modal
    modal.classList.remove('hidden');
    modal.classList.add('visible');

    // Focus on comment input
    setTimeout(() => {
        commentInput.focus();
    }, 100);
}

// Expose showFullMemory globally for visualization integration
window.showFullMemory = showFullMemory;

/**
 * Hide modal
 */
function hideModal() {
    modal.classList.remove('visible');
    modal.classList.add('hidden');

    // Clear inputs
    commentInput.value = '';
    tagInput.value = '';

    state.currentMemoryInModal = null;

    // Return focus to main input
    memoryInput.focus();
}

/**
 * Render memory details in modal
 */
function renderMemoryDetails(memory) {
    const detailsDiv = document.getElementById('memory-details');

    // Extract data
    const text = memory.raw_text;
    const created = new Date(memory.created_at).toLocaleString();
    const entities = memory.entities || [];
    const keywords = memory.keywords || [];
    const tags = memory.metadata?.tags || [];
    const sentiment = memory.sentiment !== null && memory.sentiment !== undefined
        ? (memory.sentiment > 0 ? 'Positive' : memory.sentiment < 0 ? 'Negative' : 'Neutral')
        : 'Unknown';
    const interactionCount = memory.interaction_count || 0;

    // Build HTML
    let html = `
        <div class="full-text">${escapeHtml(text)}</div>
        <div class="metadata">
            <div class="metadata-item">
                <span class="metadata-label">Created:</span>
                <span>${created}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Interactions:</span>
                <span>${interactionCount}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Sentiment:</span>
                <span>${sentiment}</span>
            </div>
    `;

    // Entities
    if (entities.length > 0) {
        html += `
            <div class="metadata-item">
                <span class="metadata-label">Entities:</span>
                <div>
        `;
        entities.forEach(entity => {
            html += `<span class="entity-tag">${escapeHtml(entity.text)} (${entity.type})</span>`;
        });
        html += `</div></div>`;
    }

    // Keywords
    if (keywords.length > 0) {
        html += `
            <div class="metadata-item">
                <span class="metadata-label">Keywords:</span>
                <div>
        `;
        keywords.forEach(kw => {
            const kwText = typeof kw === 'object' ? kw.keyword : kw;
            html += `<span class="keyword-tag">${escapeHtml(kwText)}</span>`;
        });
        html += `</div></div>`;
    }

    // Tags
    if (tags.length > 0) {
        html += `
            <div class="metadata-item">
                <span class="metadata-label">Tags:</span>
                <div>
        `;
        tags.forEach(tag => {
            html += `<span class="tag-badge">${escapeHtml(tag)}</span>`;
        });
        html += `</div></div>`;
    }

    html += `</div>`;

    detailsDiv.innerHTML = html;
}

// ============================================================================
// Interactions (Comment, Tag)
// ============================================================================

/**
 * Handle adding a comment
 */
async function handleAddComment() {
    if (!state.currentMemoryInModal) {
        return;
    }

    const commentText = commentInput.value.trim();
    if (!commentText) {
        showFeedback('Please enter a comment', 'error');
        return;
    }

    try {
        addCommentBtn.disabled = true;
        addCommentBtn.textContent = 'Adding...';

        await api.addComment(state.currentMemoryInModal.id, commentText);

        showFeedback('Comment added', 'success');
        commentInput.value = '';

        // Refresh the memory details
        const updatedMemory = await api.getMemory(state.currentMemoryInModal.id);
        renderMemoryDetails(updatedMemory);
        state.currentMemoryInModal = updatedMemory;
    } catch (error) {
        console.error('Failed to add comment:', error);
        showFeedback('Failed to add comment', 'error');
    } finally {
        addCommentBtn.disabled = false;
        addCommentBtn.textContent = 'Comment';
    }
}

/**
 * Handle adding a tag
 */
async function handleAddTag() {
    if (!state.currentMemoryInModal) {
        return;
    }

    const tag = tagInput.value.trim();
    if (!tag) {
        showFeedback('Please enter a tag', 'error');
        return;
    }

    try {
        addTagBtn.disabled = true;
        addTagBtn.textContent = 'Adding...';

        await api.addTag(state.currentMemoryInModal.id, tag);

        showFeedback('Tag added', 'success');
        tagInput.value = '';

        // Refresh the memory details
        const updatedMemory = await api.getMemory(state.currentMemoryInModal.id);
        renderMemoryDetails(updatedMemory);
        state.currentMemoryInModal = updatedMemory;
    } catch (error) {
        console.error('Failed to add tag:', error);
        showFeedback('Failed to add tag', 'error');
    } finally {
        addTagBtn.disabled = false;
        addTagBtn.textContent = 'Tag';
    }
}

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Get random number in range
 */
function randomInRange(min, max) {
    return Math.random() * (max - min) + min;
}

// ============================================================================
// Lifecycle
// ============================================================================

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    stopMemoryPolling();
    // Clear all snippet timers
    state.snippetTimers.forEach(timerId => clearTimeout(timerId));
});
