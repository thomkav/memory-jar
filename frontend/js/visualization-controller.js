/**
 * Visualization Controller
 *
 * Integrates the 3D visualization with the main Memory Jar application.
 * Handles toggling, lifecycle management, and interaction between
 * visualization and main UI.
 */

import { MemoryJarVisualization } from './visualization.js';

class VisualizationController {
    constructor() {
        this.viz = null;
        this.isVisible = false;

        // DOM elements
        this.toggleBtn = document.getElementById('toggle-viz-btn');
        this.vizContainer = document.getElementById('visualization-container');
        this.closeBtn = document.getElementById('close-viz-btn');
        this.memoryCountEl = document.getElementById('viz-memory-count');
        this.fpsEl = document.getElementById('viz-fps');

        // Stats update interval
        this.statsInterval = null;

        // Bind methods
        this.show = this.show.bind(this);
        this.hide = this.hide.bind(this);
        this.toggle = this.toggle.bind(this);
        this.updateStats = this.updateStats.bind(this);

        this.init();
    }

    /**
     * Initialize controller
     */
    init() {
        // Set up event listeners
        if (this.toggleBtn) {
            this.toggleBtn.addEventListener('click', this.toggle);
        }

        if (this.closeBtn) {
            this.closeBtn.addEventListener('click', this.hide);
        }

        // Initialize visualization (but don't show it)
        this.viz = new MemoryJarVisualization('visualization-canvas');

        console.log('Visualization controller initialized');
    }

    /**
     * Show the visualization
     */
    async show() {
        if (this.isVisible) return;

        try {
            // Show container
            this.vizContainer.classList.remove('hidden');
            this.vizContainer.classList.add('visible');

            // Start visualization
            await this.viz.start();

            // Start stats update
            this.startStatsUpdate();

            this.isVisible = true;

            console.log('Visualization shown');
        } catch (error) {
            console.error('Failed to show visualization:', error);
            this.hide();
        }
    }

    /**
     * Hide the visualization
     */
    hide() {
        if (!this.isVisible) return;

        // Stop stats update
        this.stopStatsUpdate();

        // Stop visualization
        this.viz.stop();

        // Hide container
        this.vizContainer.classList.remove('visible');
        this.vizContainer.classList.add('hidden');

        this.isVisible = false;

        console.log('Visualization hidden');
    }

    /**
     * Toggle visualization visibility
     */
    toggle() {
        if (this.isVisible) {
            this.hide();
        } else {
            this.show();
        }
    }

    /**
     * Refresh visualization data
     */
    async refresh() {
        if (this.isVisible && this.viz) {
            await this.viz.refresh();
            this.updateStats();
        }
    }

    /**
     * Start updating stats display
     */
    startStatsUpdate() {
        this.updateStats();
        this.statsInterval = setInterval(this.updateStats, 1000);
    }

    /**
     * Stop updating stats display
     */
    stopStatsUpdate() {
        if (this.statsInterval) {
            clearInterval(this.statsInterval);
            this.statsInterval = null;
        }
    }

    /**
     * Update stats display
     */
    updateStats() {
        if (!this.viz) return;

        // Update memory count
        const count = this.viz.memories.length;
        if (this.memoryCountEl) {
            this.memoryCountEl.textContent = `${count} ${count === 1 ? 'memory' : 'memories'}`;
        }

        // Update FPS
        const fps = this.viz.getFPS();
        if (this.fpsEl) {
            this.fpsEl.textContent = `${fps} FPS`;

            // Color code FPS
            if (fps >= 30) {
                this.fpsEl.style.color = '#4CAF50'; // Green
            } else if (fps >= 20) {
                this.fpsEl.style.color = '#FF9800'; // Orange
            } else {
                this.fpsEl.style.color = '#F44336'; // Red
            }
        }
    }
}

// Initialize controller when DOM is ready
let vizController = null;

function initVisualizationController() {
    vizController = new VisualizationController();

    // Make it globally accessible for integration with main app
    window.vizController = vizController;

    // Expose method to refresh visualization when new memories are added
    window.refreshVisualization = async () => {
        if (vizController) {
            await vizController.refresh();
        }
    };
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initVisualizationController);
} else {
    initVisualizationController();
}

export { VisualizationController };
