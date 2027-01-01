# Complete scene-camera videos

The original archived run 49300308130 retains 896 observer-camera messages across 26 Gazebo robot models. C01–C12 have 35 frames each; C13–C26 have 34. These are distinct simulation camera streams (320 × 240 RGB, about 5 Hz), not generated imagery. They document motion commissioning, not the separate algorithm-specific missions, SLAM sessions or physical robots. MP4 repeats the final frame solely to retain its display duration; GIF timing is quantized to centiseconds. Per-source-pixel hashes, MCAP digest, video hash and timestamps are recorded.

Reproduce from repository root with Python, Pillow and ffmpeg:

```bash
python scripts/portfolio_video/export_scene_videos.py /path/to/archives --manifest robots/rendered_archives.json --out /tmp/scene-videos
python scripts/portfolio_video/install_videos.py /tmp/scene-videos
```

Original ZIP IDs and SHA-256 values are pinned in [rendered_archives.json](../../robots/rendered_archives.json). The exporter fails closed if archive, revision, message count or frame order is wrong. The installer validates source provenance against the existing per-robot metadata before modifying README links. The one-time publication workflow for the portfolio branch has been removed; the videos are now published through the [reviewed-previews workflow](../../.github/workflows/publish-reviewed-videos.yml).

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
