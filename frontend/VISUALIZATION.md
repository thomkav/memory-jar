# Memory Jar 3D Visualization

## Overview

The 3D visualization system renders memories as particles in Three.js-based 3D space, providing an immersive "looking into the jar" experience.

## Features

### Core Rendering
- **Particle System**: Efficient WebGL rendering using Three.js Points for 1000+ memories
- **3D Coordinates**: Uses UMAP projection data from backend (x, y, z coordinates)
- **Performance Optimized**: Maintains 30+ FPS with large datasets

### Visual Encoding
- **Depth-based Opacity**: Surface memories (depth=0) are opaque, deep memories (depth=1) are translucent
- **Size-based Recency**: Recently created/interacted memories appear larger
- **Sentiment Hue**: Slight color variation based on sentiment score
- **User Position**: Distinct marker showing user's current location in space

### Interaction
- **Camera Controls**: Orbit controls (drag to rotate, scroll to zoom)
- **Click Detection**: Click on particles to view full memory details
- **Responsive**: Adapts to window resizing
- **Toggle On/Off**: Optional feature that can be shown/hidden

## Architecture

### Components

```
frontend/
├── js/
│   ├── visualization.js           # Main visualization class
│   ├── visualization-controller.js # Integration controller
│   └── api-client.js              # API communication
├── css/
│   └── style.css                  # Visualization styles
└── test-visualization.html        # Standalone test harness
```

### Data Flow

```
Backend UMAP Projection
    ↓
GET /api/visualization/projection
    ↓
{
  memories: [
    {
      id: "uuid",
      x: float,
      y: float,
      z: float,
      depth: 0-1,
      created_at: timestamp,
      interaction_count: int,
      sentiment: -1 to 1,
      preview: "text..."
    }
  ],
  user_position: [x, y, z]
}
    ↓
MemoryJarVisualization
    ↓
Three.js Scene Rendering
```

## Implementation Details

### MemoryJarVisualization Class

**Location**: `frontend/js/visualization.js`

**Key Methods**:
- `init()`: Set up Three.js scene, camera, renderer, controls
- `loadMemories()`: Fetch projection data from API
- `createParticleSystem()`: Generate particle geometry and materials
- `updateUserPosition(x, y, z)`: Move user marker
- `animate()`: Main render loop
- `onMouseClick()`: Handle particle selection via raycasting

**Configuration**:
```javascript
{
    particleSize: 0.05,           // Base particle size
    userMarkerSize: 0.15,         // User position marker size
    cameraDistance: 10,           // Initial camera position
    maxParticles: 10000,          // Performance limit
    depthOpacityRange: [0.1, 1.0], // [deep, surface]
    sizeRange: [0.02, 0.1],       // [old, recent]
    backgroundColor: 0xffffff,     // White background
    particleColor: 0x4A90E2,      // Blue particles
    userMarkerColor: 0xFF6B6B     // Red user marker
}
```

### Shader-based Rendering

Uses custom GLSL shaders for efficient particle rendering:

**Vertex Shader**:
- Per-particle size and opacity attributes
- Size scaling based on camera distance
- Color variation support

**Fragment Shader**:
- Circular particle texture
- Alpha blending for depth visualization
- Additive blending for glow effect

### Performance Optimizations

1. **BufferGeometry**: Uses typed arrays for efficient GPU transfer
2. **Points Rendering**: Single draw call for all particles
3. **Texture Atlas**: Shared particle texture
4. **Frustum Culling**: Automatic by Three.js
5. **Level of Detail**: Smaller particles at distance (perspective)
6. **Disposal Management**: Proper cleanup when stopping

## Integration with Main App

### Controller Pattern

`VisualizationController` manages lifecycle and integration:

```javascript
// Show visualization
window.vizController.show();

// Hide visualization
window.vizController.hide();

// Refresh data
window.refreshVisualization();
```

### Event Coordination

- **Memory Click**: Triggers `window.showFullMemory(memory)` from main app
- **Data Refresh**: Called when new memories are added
- **Stats Update**: Real-time FPS and memory count display

## Usage

### Basic Integration

```html
<!-- Include Three.js from CDN -->
<script type="module" src="js/visualization-controller.js"></script>
```

### Toggle Button

```html
<button id="toggle-viz-btn" class="toggle-viz-btn">
    <span class="viz-icon">3D</span>
</button>
```

### API Requirements

Backend must implement:

```
GET /api/visualization/projection

Response:
{
    "memories": [
        {
            "id": "uuid",
            "x": float,
            "y": float,
            "z": float,
            "depth": float (0-1),
            "created_at": "ISO-8601",
            "interaction_count": int,
            "word_count": int,
            "sentiment": float (-1 to 1),
            "preview": "first 50 chars..."
        }
    ],
    "user_position": [x, y, z]
}
```

## Testing

### Standalone Test

Open `test-visualization.html` in a browser:
- Generates 100 mock memories in a spiral pattern
- Tests particle rendering, camera controls, click detection
- Displays real-time FPS and memory count

### Manual Testing Checklist

- [ ] Scene initializes without errors
- [ ] Particles render at correct positions
- [ ] Camera controls work (drag, zoom, rotate)
- [ ] User marker is visible and distinct
- [ ] Clicking particles triggers memory display
- [ ] FPS remains above 30 with 1000 memories
- [ ] Window resize updates viewport correctly
- [ ] Toggle button shows/hides visualization
- [ ] Stats display updates in real-time
- [ ] Depth-based opacity is visible
- [ ] Size variation based on recency works

### Performance Benchmarks

| Memory Count | Target FPS | Typical FPS (Desktop) | Typical FPS (Mobile) |
|--------------|------------|----------------------|---------------------|
| 100          | 60         | 60                   | 60                  |
| 500          | 60         | 60                   | 45-60               |
| 1000         | 30         | 50-60                | 30-45               |
| 5000         | 30         | 30-45                | 15-30               |
| 10000        | 30         | 20-30                | 10-20               |

## Browser Compatibility

- **Chrome/Edge**: Full support (recommended)
- **Firefox**: Full support
- **Safari**: Full support (iOS 15+)
- **WebGL Required**: Fallback message if unavailable

## Future Enhancements

### Potential Improvements
- [ ] Particle trails showing navigation path
- [ ] Clustering visualization with color-coded topics
- [ ] Time-lapse mode showing memory accumulation
- [ ] VR/AR support for immersive exploration
- [ ] Edge visualization (connections between memories)
- [ ] Search highlighting in 3D space
- [ ] Export 3D scene as image/video
- [ ] Custom camera paths and bookmarks

### Known Limitations
- Large datasets (>10k memories) may impact mobile performance
- Raycasting for click detection has limited precision
- No edge rendering yet (connections between memories)
- User position interpolation not animated in visualization

## Dependencies

- **Three.js**: v0.160.0 (loaded from CDN)
  - `three.module.js` - Core library
  - `OrbitControls.js` - Camera controls
- **No additional dependencies required**

## File Sizes

- `visualization.js`: ~15 KB
- `visualization-controller.js`: ~5 KB
- CSS additions: ~3 KB
- Total overhead: ~23 KB + Three.js CDN

## License

Part of Memory Jar project - see main LICENSE file.
