# Memory Jar User Guide

Welcome to Memory Jar - an organic knowledge management system that lets your notes and thoughts naturally surface based on context and relevance.

## What is Memory Jar?

Memory Jar is a personal knowledge management system inspired by the way human memory works. Unlike traditional note-taking apps that require manual organization into folders and tags, Memory Jar:

- **Automatically organizes** your notes using AI and semantic understanding
- **Surfaces memories organically** based on what you're currently thinking about
- **Creates connections** between related notes automatically
- **Visualizes your knowledge** as an explorable 3D space
- **Gets smarter over time** as it learns from your interactions

## Getting Started

### First Launch

1. Start the application using Docker Compose (see README.md for setup)
2. Open your browser to `http://localhost:3000`
3. You'll see a clean white screen with a single text input field

### Creating Your First Memory

1. Click in the text input field (it will auto-focus)
2. Type your thought, note, or idea
3. Press Enter or click the Submit button
4. Your note is saved and will be processed in the background

**Example first notes:**
```
I want to learn more about machine learning
Had a great conversation with Alice about AI safety today
Need to read the transformer paper
```

### How Memories Surface

After creating a few notes, you'll start seeing **memory snippets** appear around the input field. These are:

- **Contextually relevant** to what you're currently writing or thinking about
- **Positioned peripherally** so they don't interrupt your flow
- **Ephemeral** - they fade in gently, stay for 10-15 seconds, then fade out

Think of these as thoughts "bubbling up" from your memory jar, similar to how your own memories surface when you're thinking about related topics.

## Core Concepts

### The Memory Space

Your notes exist in a high-dimensional semantic space. Notes about similar topics are naturally closer together. The system uses this spatial relationship to:

- Find related memories
- Surface contextually relevant notes
- Create automatic connections

### Depth

Each memory has a **depth** score that determines how likely it is to surface:

- **Surface memories** (depth < 0.3): Recent, frequently accessed, or highly relevant
- **Mid-depth memories** (0.3 - 0.7): Less recent but still accessible
- **Deep memories** (> 0.7): Old, rarely accessed, or less relevant

Depth is calculated from:
- Distance from your current position in memory space
- How recently you've interacted with it
- Local density (sparse areas feel "deeper")
- Whether you've "pinned" it (coming soon)

### Your Position

You have a position in the memory space that updates as you:

- Create new notes (moves to the new note's location)
- Click on surfaced memories (moves toward that memory)
- Explore the visualization (discussed below)

Your position determines which memories are close enough to surface.

### Automatic Connections

Memory Jar automatically creates connections (edges) between memories based on:

- **Shared entities**: Memories that mention the same people, places, or concepts
- **Temporal proximity**: Notes created around the same time
- **Interaction patterns**: Notes you view together in the same session
- **Semantic similarity**: Notes about similar topics

These connections strengthen the more you interact with related memories.

## Interacting with Memories

### Viewing Full Text

1. Click on any surfaced memory snippet
2. A modal/overlay appears showing:
   - Full text
   - Creation date
   - Sentiment (positive/negative tone)
   - Extracted keywords
   - Named entities (people, places, organizations)
   - Connected memories

### Adding Comments

1. Open a memory (click on snippet)
2. Look for the comment input field
3. Type your reflection or additional thought
4. Submit

The comment becomes a new memory automatically linked to the original.

### Tagging

1. Open a memory
2. Add a tag (e.g., "project", "idea", "follow-up")
3. The system automatically creates connections between all memories with the same tag

## The 3D Visualization

Click the visualization toggle to see your memory jar in 3D space.

### What You See

- **Particles**: Each memory is a particle in 3D space
- **Opacity**: Faded memories are "deeper" (less likely to surface)
- **Size**: Larger particles are more recently accessed or important
- **Your position**: Marked with a special indicator
- **Clusters**: Related memories naturally group together

### Navigation

- **Drag**: Rotate the view
- **Scroll**: Zoom in/out
- **Click particle**: View that memory
- **Hover**: Preview memory text

### Understanding the Space

- **Tight clusters**: Strongly related notes (e.g., all notes about a specific project)
- **Scattered areas**: Diverse topics with loose connections
- **Distance**: Farther = less semantically similar

## Best Practices

### Writing Notes

**Good:**
```
Had insight about attention mechanisms - they're like database queries where Q, K, V are learned
Met with the product team, discussed user retention strategy
Interesting paper on RLHF - using human feedback to align language models
```

**Too short (less useful):**
```
Good meeting
Read paper
Ideas
```

**Aim for:**
- At least one complete sentence
- Specific people, places, or concepts
- Context that future-you will understand

### Building Your Memory Jar

1. **Use it daily**: Add at least 3-5 notes per day
2. **Follow curiosity**: When a memory surfaces, interact with it
3. **Add comments**: Build on surfaced memories with new thoughts
4. **Trust the system**: Don't manually organize - let semantic relationships emerge

### Exploring Connections

1. Notice which memories surface together
2. Click through to see automatic connections
3. Add tags to reinforce relationships you discover
4. Use the visualization to explore clusters

## Advanced Features

### Export/Backup

Export all your data including embeddings:

```bash
curl http://localhost:5000/api/export > my-memories.json
```

This includes:
- All memory text
- Semantic embeddings
- Connections
- Metadata

### Import/Restore

Restore from backup:

```bash
curl -X POST http://localhost:5000/api/import \
  -H "Content-Type: application/json" \
  -d @my-memories.json
```

### Position Control

Return to the center of your memory space:

```bash
curl -X POST http://localhost:5000/api/position \
  -H "Content-Type: application/json" \
  -d '{"strategy": "centroid"}'
```

### Configuration

See `CONFIGURATION.md` for tuning retrieval parameters, depth weights, and visualization settings.

## Privacy & Data

- **Local-first**: All data stays on your machine
- **No cloud**: Nothing is sent to external servers
- **Full control**: Export/delete anytime
- **Open source**: Inspect the code

## Troubleshooting

### Memories not surfacing

- Have you created at least 10 memories? System needs a baseline corpus
- Try creating a new note about a topic you've written about before
- Check your position: `curl http://localhost:5000/api/position`

### Slow performance

- Check system resources (Docker containers)
- If corpus > 10,000 memories, consider archiving old notes
- See performance tuning in `CONFIGURATION.md`

### Unexpected connections

- This is actually good! The system may be finding patterns you didn't notice
- Click through to understand why memories are connected
- If truly wrong, the connection will weaken as you don't interact with it

### Lost data

- Use regular backups: `./scripts/backup.sh` (if available)
- Check Docker volumes are persisted
- See recovery procedures in README.md

## Philosophy

Memory Jar is designed around these principles:

1. **Reduce cognitive overhead**: Don't make users organize manually
2. **Augment human memory**: Surface relevant information when needed
3. **Respect natural patterns**: How connections form, how importance fades
4. **Progressive disclosure**: Show what's relevant, hide what's not
5. **Learn from interaction**: The system improves as you use it

The goal is to feel less like a database and more like your own memory - imperfect, associative, but deeply personal.

## Getting Help

- Check README.md for setup issues
- See CONFIGURATION.md for tuning
- Review the API documentation at `http://localhost:5000/docs`
- Open an issue on GitHub

## What's Next?

Try these to get the most from Memory Jar:

1. **Week 1**: Add 20-30 diverse notes
2. **Week 2**: Start interacting with surfaced memories
3. **Week 3**: Explore the visualization, discover clusters
4. **Week 4**: Add comments and tags, see how connections strengthen
5. **Month 2+**: Trust the system, let it surprise you with useful connections
