# Known-pose RGB-D benchmark

Source [rendered fleet run](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49300308130), batch artifact 16759992743. Download the seven ZIPs named by artifact ID in [the manifest](../rendered_archives.json). From repository root, with NumPy, SciPy, Pillow, PyYAML, mcap 1.7.0, mcap-ros2-support 0.7.0, and CPU PyTorch 2.15, run the following.

```bash
python scripts/rendered_fleet/extract_verified.py /path/to/archives
unzip /path/to/archives/16759992743.zip -d /tmp/dynnav-rgbd
python scripts/rendered_fleet/train_rgbd.py /tmp/dynnav-rgbd
```

Only matching RGB and depth timestamps inside the Ground Truth CSV interval are used. Camera origins use interpolated Gazebo planar poses and nominal SDF extrinsics. Each trajectory row contains seconds, camera XYZ in metres and yaw in radians. A lateral 11 cm offset is compensated by reprojection with rounded pixel indices. Occlusions, non-planar roll and pitch are uncorrected. The first 12 synchronized frames train each model and the remainder test it. These are temporally adjacent observations in a simple simulated scene.

- [C23](C23.json) learns 256 isotropic 3D Gaussians using pinhole covariance projection, front-to-back alpha composition and RGB plus depth loss. The [PLY](c23.ply) stores learned centers and colors. The [checkpoint](c23.npz) also includes scale and opacity. Mean test color MSE was 0.01295 versus 0.01957 for constant color. Depth RMSE was 0.709 m, limiting geometric accuracy.
- [C24](C24.json) trains the existing depth-supervised volumetric field on its own robot's camera. The two seeds gave PSNR 40.19 and 41.78 dB and depth RMSE 0.088 and 0.073 m. Low color variance makes high PSNR relatively easy. See the [first](c24_trained_field_2026.pt) and [second](c24_trained_field_2027.pt) checkpoints.

These are separate camera views. The scores do not rank the models against each other. Known-pose reconstruction does not validate SLAM or online control.

---

## Navigation

- [DynNav project root](../../README.md)
- [Parent directory guide](../README.md)
