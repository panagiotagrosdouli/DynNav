# Resolved-environment audit findings — 2026-12-16

Source: [repository quality workflow 49736008606](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49736008606).
Artifact 16969937969 (repository-quality), ZIP SHA-256
`7234f80edf457a9a2504961debf9a4d75818a794175aa9634f29f8c849ce7c5d`.
The downloaded archive passed CRC verification and matched this SHA-256.
The checked-out revision reported by the artifact was
`69d14a86d9965afd2a3e3c8d64dca59aa89fd6b2`.

| Package | Resolved vulnerable version | Unique advisory IDs in audit | Patched minimum from report |
|---|---|---|---|
| Black | 25.12.0 | PYSEC-2026-2121, PYSEC-2026-2120, CVE-2026-114134 | 26.10.1 |
| pytest | 8.4.2 | PYSEC-2026-1845 | 9.0.3 |

The scanner returned six entries, including two repeated identifiers:
four unique IDs across two development tools. Update the dev extra to require
the highest fixed minimum for each package, within the respective major
version. No ignored advisory or lowered failure threshold. These fixes still
require a fresh vulnerability audit and Python 3.10–3.12 CI compatibility.
This is not evidence that the full runtime dependency graph is vulnerability-free.

The same archive inventoried 4,242 tracked files, 495 directories (496 with
the root), 1,733 Python sources, 1,158 static local-import edges, 17 duplicate
source-content groups, zero Python parse errors, and zero missing/nonregular
tracked paths. This is a structural inventory, not execution of every file.

The folder audit identified two diagnostics: malformed legacy
`ros2_ws/lidar_slam_tb3/src/tb3_sim_bringup/package.xml` (dependencies outside
the package element) and two `nav_research` package declarations in different
workspaces. Move the dependency elements into the XML root without changing
their names or claiming Gazebo Classic compatibility on Jazzy. Preserve the
two historical package declarations and build their workspaces separately.
Do not delete duplicate source candidates automatically.

The new workflow log summary exposes package/advisory IDs even when the
scanner fails, while keeping its original nonzero exit status and artifact.
No historical experiments or raw data changed.


## Verified follow-up

All six workflows on PR #503 completed successfully, including
[quality run 49737485724](https://github.com/panagiotagrosdouli/DynNav/actions/runs/49737485724).
Artifact 16970804263 passed CRC and SHA-256 verification
(eea6d7865297184e6d0280b0ffb899f7cbf06320b1d9fc66b44bfd730fd98e1a).
The artifact's recorded checkout was f8a1d001d69d4650dec2b0e6a3e191188463fcea.
The audit report contains 97 distribution entries, including one skipped
editable project (dynnav); 96 were scanned, with zero reported advisories.
Resolved Black 26.12.0 and pytest 9.2.0 have no reported advisories in this
scan. The only remaining folder finding is the historical duplicate ROS
package name across separate workspaces. This is not a security certificate
for DynNav or a scan of all possible extras, ROS, or OS packages.
