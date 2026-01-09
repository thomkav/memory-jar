/**
 * API Client for Memory Jar backend
 */

const API_BASE_URL = '/api';

class MemoryJarAPI {
    constructor(baseUrl = API_BASE_URL) {
        this.baseUrl = baseUrl;
    }

    /**
     * Create a new memory
     * @param {string} text - Memory text content
     * @returns {Promise<Object>} Created memory object
     */
    async createMemory(text) {
        const response = await fetch(`${this.baseUrl}/memories`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ text }),
        });

        if (!response.ok) {
            throw new Error(`Failed to create memory: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Get a memory by ID
     * @param {string} memoryId - Memory UUID
     * @returns {Promise<Object>} Memory object
     */
    async getMemory(memoryId) {
        const response = await fetch(`${this.baseUrl}/memories/${memoryId}`);

        if (!response.ok) {
            throw new Error(`Failed to get memory: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Surface memories based on current position and depth
     * @param {Object} options - Query options
     * @returns {Promise<Array>} Array of surfaced memories
     */
    async surfaceMemories(options = {}) {
        const params = new URLSearchParams(options);
        const response = await fetch(`${this.baseUrl}/memories/surface?${params}`);

        if (!response.ok) {
            throw new Error(`Failed to surface memories: ${response.statusText}`);
        }

        const data = await response.json();
        return data.memories || [];  // Extract memories array from response
    }

    /**
     * Update user position in embedding space
     * @param {Object} positionData - Position data
     * @returns {Promise<Object>} Updated position
     */
    async updatePosition(positionData) {
        const response = await fetch(`${this.baseUrl}/position`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(positionData),
        });

        if (!response.ok) {
            throw new Error(`Failed to update position: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Get 3D projection data for visualization
     * @returns {Promise<Object>} Projection data
     */
    async getProjection() {
        const response = await fetch(`${this.baseUrl}/visualization/projection`);

        if (!response.ok) {
            throw new Error(`Failed to get projection: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Get current configuration
     * @returns {Promise<Object>} Configuration object
     */
    async getConfig() {
        const response = await fetch(`${this.baseUrl}/config`);

        if (!response.ok) {
            throw new Error(`Failed to get config: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Reset parameters to default values
     * @returns {Promise<Object>} Success message
     */
    async resetParameters() {
        const response = await fetch(`${this.baseUrl}/config/reset`, {
            method: 'POST',
        });

        if (!response.ok) {
            throw new Error(`Failed to reset parameters: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Record interaction with a memory
     * @param {string} memoryId - Memory UUID
     * @param {string} interactionType - Type of interaction (e.g., 'view', 'comment', 'tag')
     * @returns {Promise<Object>} Interaction result
     */
    async recordInteraction(memoryId, interactionType = 'view') {
        const response = await fetch(`${this.baseUrl}/memories/${memoryId}/interact`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ interaction_type: interactionType }),
        });

        if (!response.ok) {
            throw new Error(`Failed to record interaction: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Add comment to a memory
     * @param {string} memoryId - Memory UUID
     * @param {string} commentText - Comment text
     * @returns {Promise<Object>} New comment memory
     */
    async addComment(memoryId, commentText) {
        const response = await fetch(`${this.baseUrl}/memories/${memoryId}/comment`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ text: commentText }),
        });

        if (!response.ok) {
            throw new Error(`Failed to add comment: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Add tag to a memory
     * @param {string} memoryId - Memory UUID
     * @param {string} tag - Tag name
     * @returns {Promise<Object>} Updated memory
     */
    async addTag(memoryId, tag) {
        const response = await fetch(`${this.baseUrl}/memories/${memoryId}/tag`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ tag }),
        });

        if (!response.ok) {
            throw new Error(`Failed to add tag: ${response.statusText}`);
        }

        return response.json();
    }

    /**
     * Health check
     * @returns {Promise<Object>} Health status
     */
    async healthCheck() {
        const response = await fetch('/health');

        if (!response.ok) {
            throw new Error(`Health check failed: ${response.statusText}`);
        }

        return response.json();
    }
}

// Create global API client instance
const api = new MemoryJarAPI();
