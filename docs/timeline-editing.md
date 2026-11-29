# Timeline editing (v0.13.0)

Edit the finished reel directly on the timeline. Captions and picture are not re-rendered: the new file is cut from the finished video, so what you see is what you get.

Toolbar above the timeline (also keys): Undo `Ctrl+Z`, Redo `Ctrl+Shift+Z`, Split at playhead `S`, Delete selected shot `Del`, Move shot earlier/later `Alt+←` `Alt+→`, Slow x0.5, Speed x2, Reverse, Freeze 1 s at playhead.
Click a shot to select it. Words, waveform and shot list follow every edit. Split is instant; the other edits take a few seconds (ffmpeg).

Command line: `01world-montage edit in.mp4 -o out.mp4 --seg 2-3 --seg 0-1 --seg 3-4@2 --seg f1.2:0.5`
- `A-B` keep seconds A to B, in the order you list them (this is also reorder).
- `@SPEED` 0.25 to 4. `r` at the end reverses. `fT:SEC` freezes the frame at T for SEC seconds.
- Speed ramp: `A-B@FROM>TO` (for example `0-6@1>4`) eases the speed smoothly from FROM to TO across the clip (12 slices, smoothstep curve). Audio follows the same speeds. Plain `A-B@2` is unchanged.

Limits: "Apply edits & re-render" in the Inspector re-renders from the original video and drops timeline edits. Transitions between edited shots are hard cuts. Drag-to-trim by dragging shot edges is not built yet.
