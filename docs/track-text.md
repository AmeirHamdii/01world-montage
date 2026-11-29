# Text tracked on footage (v0.15.1)

    01world-montage track-text in.mp4 --text "01 World|حلقة جديدة" --at 0.5,0.3 --start 0.5 --end 4 --size 0.5 --behind -o out.mp4

The camera motion is measured with OpenCV (free, no Blender needed) and the title moves, scales and rotates with the scene, like text painted on the wall. `--at X,Y` is the anchor in the frame at `--start` (fractions of the frame). `--behind` keeps the person in front of the text. `--follow 0..1` blends scene-locked with fixed on screen. `--3d` uses a Blender 3D title (needs Blender).
Scene cuts are detected: the title ends before a cut because it cannot follow across one.
Limits: similarity motion (pan, zoom, roll), not full 3D perspective; moving people on the anchor area can pull the track; the matte edge is soft.
