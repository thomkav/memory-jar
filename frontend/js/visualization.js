/**
 * 3D Visualization Module for Memory Jar
 *
 * Renders memories as particles in 3D space using Three.js.
 * Features:
 * - Particle system for efficient rendering (1000+ memories)
 * - Depth-based opacity (surface = opaque, deep = translucent)
 * - Size-based recency/interaction visualization
 * - User position indicator
 * - Interactive camera controls (orbit, zoom)
 * - Click handling for memory selection
 * - Performance optimization for large datasets
 */

import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js';
import { OrbitControls } from 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/controls/OrbitControls.js';

class MemoryJarVisualization {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.isActive = false;

        // Three.js components
        this.scene = null;
        this.camera = null;
        this.renderer = null;
        this.controls = null;

        // Particle system
        this.particleSystem = null;
        this.particles = null;
        this.particleGeometry = null;
        this.particleMaterial = null;

        // User position marker
        this.userMarker = null;

        // Memory data
        this.memories = [];
        this.memoryIndexMap = new Map(); // Maps particle index to memory ID

        // Raycaster for click detection
        this.raycaster = new THREE.Raycaster();
        this.mouse = new THREE.Vector2();

        // Performance tracking
        this.frameCount = 0;
        this.lastFpsUpdate = Date.now();
        this.currentFps = 0;

        // Configuration
        this.config = {
            particleSize: 0.05,
            userMarkerSize: 0.15,
            cameraDistance: 10,
            maxParticles: 10000,
            depthOpacityRange: [0.1, 1.0], // [deep, surface]
            sizeRange: [0.02, 0.1], // [old, recent]
            backgroundColor: 0xffffff,
            particleColor: 0x4A90E2,
            userMarkerColor: 0xFF6B6B,
        };

        // Bind methods
        this.onWindowResize = this.onWindowResize.bind(this);
        this.onMouseClick = this.onMouseClick.bind(this);
        this.animate = this.animate.bind(this);
    }

    /**
     * Initialize the Three.js scene
     */
    init() {
        if (this.isActive) {
            console.warn('Visualization already initialized');
            return;
        }

        // Create scene
        this.scene = new THREE.Scene();
        this.scene.background = new THREE.Color(this.config.backgroundColor);

        // Create camera
        const aspect = this.container.clientWidth / this.container.clientHeight;
        this.camera = new THREE.PerspectiveCamera(75, aspect, 0.1, 1000);
        this.camera.position.set(0, 0, this.config.cameraDistance);

        // Create renderer
        this.renderer = new THREE.WebGLRenderer({
            antialias: true,
            alpha: true,
        });
        this.renderer.setSize(this.container.clientWidth, this.container.clientHeight);
        this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        this.container.appendChild(this.renderer.domElement);

        // Create orbit controls
        this.controls = new OrbitControls(this.camera, this.renderer.domElement);
        this.controls.enableDamping = true;
        this.controls.dampingFactor = 0.05;
        this.controls.minDistance = 2;
        this.controls.maxDistance = 50;
        this.controls.enablePan = true;
        this.controls.enableZoom = true;

        // Add lights
        const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
        this.scene.add(ambientLight);

        const directionalLight = new THREE.DirectionalLight(0xffffff, 0.4);
        directionalLight.position.set(5, 5, 5);
        this.scene.add(directionalLight);

        // Create user position marker
        this.createUserMarker();

        // Add event listeners
        window.addEventListener('resize', this.onWindowResize);
        this.renderer.domElement.addEventListener('click', this.onMouseClick);

        this.isActive = true;

        console.log('3D Visualization initialized');
    }

    /**
     * Create the user position marker
     */
    createUserMarker() {
        const geometry = new THREE.SphereGeometry(this.config.userMarkerSize, 16, 16);
        const material = new THREE.MeshPhongMaterial({
            color: this.config.userMarkerColor,
            emissive: this.config.userMarkerColor,
            emissiveIntensity: 0.3,
        });

        this.userMarker = new THREE.Mesh(geometry, material);
        this.userMarker.position.set(0, 0, 0); // Start at origin
        this.scene.add(this.userMarker);

        // Add a subtle ring around the marker
        const ringGeometry = new THREE.RingGeometry(
            this.config.userMarkerSize * 1.2,
            this.config.userMarkerSize * 1.4,
            32
        );
        const ringMaterial = new THREE.MeshBasicMaterial({
            color: this.config.userMarkerColor,
            side: THREE.DoubleSide,
            transparent: true,
            opacity: 0.3,
        });
        const ring = new THREE.Mesh(ringGeometry, ringMaterial);
        ring.rotation.x = Math.PI / 2;
        this.userMarker.add(ring);
    }

    /**
     * Update user position marker
     */
    updateUserPosition(x, y, z) {
        if (this.userMarker) {
            this.userMarker.position.set(x, y, z);
        }
    }

    /**
     * Load and render memory data
     */
    async loadMemories() {
        try {
            console.log('Fetching projection data...');
            const data = await api.getProjection();

            if (!data || !data.memories || data.memories.length === 0) {
                console.warn('No projection data available');
                return;
            }

            this.memories = data.memories;
            console.log(`Loaded ${this.memories.length} memories`);

            // Update user position if available
            if (data.user_position) {
                const [x, y, z] = data.user_position;
                this.updateUserPosition(x, y, z);
            }

            // Create or update particle system
            this.createParticleSystem();

        } catch (error) {
            console.error('Failed to load memories:', error);
        }
    }

    /**
     * Create particle system from memory data
     */
    createParticleSystem() {
        // Remove existing particle system
        if (this.particleSystem) {
            this.scene.remove(this.particleSystem);
            this.particleGeometry.dispose();
            this.particleMaterial.dispose();
        }

        const count = Math.min(this.memories.length, this.config.maxParticles);

        // Create geometry
        this.particleGeometry = new THREE.BufferGeometry();

        // Position, color, and size arrays
        const positions = new Float32Array(count * 3);
        const colors = new Float32Array(count * 3);
        const sizes = new Float32Array(count);
        const opacities = new Float32Array(count);

        // Clear index map
        this.memoryIndexMap.clear();

        // Calculate min/max for normalization
        const now = Date.now();
        const timestamps = this.memories.map(m => new Date(m.created_at).getTime());
        const minTime = Math.min(...timestamps);
        const maxTime = Math.max(...timestamps);
        const timeRange = maxTime - minTime || 1;

        // Process each memory
        for (let i = 0; i < count; i++) {
            const memory = this.memories[i];

            // Position
            positions[i * 3] = memory.x;
            positions[i * 3 + 1] = memory.y;
            positions[i * 3 + 2] = memory.z;

            // Color (use particle color with slight variation based on sentiment)
            const color = new THREE.Color(this.config.particleColor);
            if (memory.sentiment !== null && memory.sentiment !== undefined) {
                // Shift hue slightly based on sentiment
                const hsl = {};
                color.getHSL(hsl);
                hsl.h += (memory.sentiment * 0.1); // Slight hue shift
                color.setHSL(hsl.h, hsl.s, hsl.l);
            }
            colors[i * 3] = color.r;
            colors[i * 3 + 1] = color.g;
            colors[i * 3 + 2] = color.b;

            // Size based on recency and interaction count
            const timestamp = new Date(memory.created_at).getTime();
            const recency = (timestamp - minTime) / timeRange;
            const interactions = Math.min(memory.interaction_count || 0, 10) / 10;
            const sizeFactor = (recency * 0.6 + interactions * 0.4);
            sizes[i] = this.config.sizeRange[0] +
                       (this.config.sizeRange[1] - this.config.sizeRange[0]) * sizeFactor;

            // Opacity based on depth (if available)
            let opacity = 1.0;
            if (memory.depth !== null && memory.depth !== undefined) {
                // Invert depth: surface (0) = opaque (1), deep (1) = translucent (0.1)
                opacity = this.config.depthOpacityRange[1] -
                         (memory.depth * (this.config.depthOpacityRange[1] - this.config.depthOpacityRange[0]));
            }
            opacities[i] = opacity;

            // Store memory index mapping
            this.memoryIndexMap.set(i, memory.id);
        }

        // Set attributes
        this.particleGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
        this.particleGeometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
        this.particleGeometry.setAttribute('size', new THREE.BufferAttribute(sizes, 1));
        this.particleGeometry.setAttribute('opacity', new THREE.BufferAttribute(opacities, 1));

        // Create shader material for custom particle rendering
        this.particleMaterial = new THREE.ShaderMaterial({
            uniforms: {
                pointTexture: { value: this.createParticleTexture() }
            },
            vertexShader: `
                attribute float size;
                attribute float opacity;
                attribute vec3 color;
                varying vec3 vColor;
                varying float vOpacity;

                void main() {
                    vColor = color;
                    vOpacity = opacity;
                    vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
                    gl_PointSize = size * (300.0 / -mvPosition.z);
                    gl_Position = projectionMatrix * mvPosition;
                }
            `,
            fragmentShader: `
                uniform sampler2D pointTexture;
                varying vec3 vColor;
                varying float vOpacity;

                void main() {
                    vec4 texColor = texture2D(pointTexture, gl_PointCoord);
                    gl_FragColor = vec4(vColor, texColor.a * vOpacity);
                }
            `,
            transparent: true,
            depthWrite: false,
            blending: THREE.AdditiveBlending,
        });

        // Create particle system
        this.particleSystem = new THREE.Points(this.particleGeometry, this.particleMaterial);
        this.scene.add(this.particleSystem);

        console.log(`Created particle system with ${count} particles`);
    }

    /**
     * Create circular particle texture
     */
    createParticleTexture() {
        const canvas = document.createElement('canvas');
        canvas.width = 64;
        canvas.height = 64;

        const ctx = canvas.getContext('2d');
        const gradient = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
        gradient.addColorStop(0, 'rgba(255, 255, 255, 1)');
        gradient.addColorStop(0.5, 'rgba(255, 255, 255, 0.5)');
        gradient.addColorStop(1, 'rgba(255, 255, 255, 0)');

        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, 64, 64);

        const texture = new THREE.CanvasTexture(canvas);
        return texture;
    }

    /**
     * Handle window resize
     */
    onWindowResize() {
        if (!this.isActive) return;

        const width = this.container.clientWidth;
        const height = this.container.clientHeight;

        this.camera.aspect = width / height;
        this.camera.updateProjectionMatrix();

        this.renderer.setSize(width, height);
    }

    /**
     * Handle mouse click for particle selection
     */
    onMouseClick(event) {
        if (!this.isActive || !this.particleSystem) return;

        // Calculate mouse position in normalized device coordinates
        const rect = this.renderer.domElement.getBoundingClientRect();
        this.mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
        this.mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

        // Update raycaster
        this.raycaster.setFromCamera(this.mouse, this.camera);

        // Check for intersections with particle system
        // Note: Points intersection requires special handling
        this.raycaster.params.Points.threshold = 0.1;
        const intersects = this.raycaster.intersectObject(this.particleSystem);

        if (intersects.length > 0) {
            const index = intersects[0].index;
            const memoryId = this.memoryIndexMap.get(index);

            if (memoryId) {
                this.onMemoryClick(memoryId);
            }
        }
    }

    /**
     * Handle memory particle click
     */
    async onMemoryClick(memoryId) {
        try {
            console.log('Memory clicked:', memoryId);

            // Find memory in our data
            const memory = this.memories.find(m => m.id === memoryId);

            if (memory) {
                // Trigger the main app's memory display
                if (window.showFullMemory) {
                    window.showFullMemory(memory);
                } else {
                    console.warn('showFullMemory function not available');
                }

                // Record interaction with backend
                // This will be implemented by API Agent
                // await api.recordInteraction(memoryId);
            }
        } catch (error) {
            console.error('Failed to handle memory click:', error);
        }
    }

    /**
     * Animation loop
     */
    animate() {
        if (!this.isActive) return;

        requestAnimationFrame(this.animate);

        // Update controls
        this.controls.update();

        // Rotate user marker ring slightly for visual effect
        if (this.userMarker && this.userMarker.children.length > 0) {
            this.userMarker.children[0].rotation.z += 0.01;
        }

        // Render scene
        this.renderer.render(this.scene, this.camera);

        // Update FPS counter
        this.frameCount++;
        const now = Date.now();
        if (now - this.lastFpsUpdate >= 1000) {
            this.currentFps = this.frameCount;
            this.frameCount = 0;
            this.lastFpsUpdate = now;

            // Log FPS occasionally for debugging
            if (this.currentFps < 30) {
                console.warn(`Low FPS: ${this.currentFps}`);
            }
        }
    }

    /**
     * Start visualization
     */
    async start() {
        if (!this.isActive) {
            this.init();
        }

        await this.loadMemories();
        this.animate();

        console.log('Visualization started');
    }

    /**
     * Stop visualization
     */
    stop() {
        if (!this.isActive) return;

        // Remove event listeners
        window.removeEventListener('resize', this.onWindowResize);
        this.renderer.domElement.removeEventListener('click', this.onMouseClick);

        // Dispose of Three.js resources
        if (this.particleSystem) {
            this.scene.remove(this.particleSystem);
            this.particleGeometry.dispose();
            this.particleMaterial.dispose();
        }

        if (this.userMarker) {
            this.scene.remove(this.userMarker);
            this.userMarker.geometry.dispose();
            this.userMarker.material.dispose();
        }

        if (this.renderer) {
            this.renderer.dispose();
            this.container.removeChild(this.renderer.domElement);
        }

        this.isActive = false;

        console.log('Visualization stopped');
    }

    /**
     * Toggle visualization on/off
     */
    toggle() {
        if (this.isActive) {
            this.stop();
        } else {
            this.start();
        }
    }

    /**
     * Refresh memory data
     */
    async refresh() {
        await this.loadMemories();
    }

    /**
     * Get current FPS
     */
    getFPS() {
        return this.currentFps;
    }
}

// Export for use in main app
export { MemoryJarVisualization };
