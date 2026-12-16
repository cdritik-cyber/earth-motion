# Render the requested project in Chrome

Earth Studio offers browser controls for rendering. Use the agent's browser or desktop tools and a normal Chrome window. Respect tool permissions, account access and the user's chosen rendering method.

1. Open [Earth Studio](https://earth.google.com/studio/) in its own Chrome tab. If Google requires login or access approval, leave that to the user. Never read or copy browser credentials. If this environment has no Chrome control, give the user the absolute path to camera.esp and the manual steps below.
2. Use **File → Import** or the landing page import control. Select the generated camera.esp by absolute path through the available file chooser. Dragging the file onto Earth Studio also works. Avoid replacing unrelated unsaved projects. Check the name and timeline. Scrub the opening, middle and closing frames. Verify the location, terrain clearance, framing, direction and end hold. If necessary regenerate a new version with adjusted height, tilt or elevation and reimport.
3. For requested static markers or a route, import overlay.kml as a KML overlay. Explain that Google can store imported overlays in Drive. Leave it out for clean shots. Check label placement, especially in portrait. Keep automatic attribution unobstructed.
4. Open **Render**, check the dimensions, full frame range and preview. If cloud MP4 is available and appropriate, select **Video (.mp4)**, give the job a distinctive name and submit once. Monitor **Animation → Cloud Renders** for that exact job. Check the queue before any retry after an uncertain submission. If the UI changes, follow visible labels. Do not call undocumented endpoints. If a job outlasts the session, report its name and queue state.
5. Download the completed video. Verify the actual file with `python EM verify SHOT DOWNLOADED.mp4`, replacing EM with the absolute script path. Review a few frames if possible. If the file is inaccessible, report the queue result and download location without claiming verification.
6. For local rendering, select a new destination and keep the Chrome tab focused until completion. The user may need to grant folder access. If necessary extract the exported image archive to a fresh folder. Run `python EM encode SHOT JPEG_FOLDER`. The script checks count, sequence continuity, final dimensions, duration in frames and frame rate. Keep the original images if a check fails.

## Manual handoff

Open Earth Studio in desktop Chrome, drag camera.esp into it, preview the shot, then select **Render → Video (.mp4) → Submit** if offered. Download it from **Animation → Cloud Renders**. If unavailable, select a local JPEG sequence and tell the agent where it was saved.

[Import](https://earth.google.com/studio/docs/the-basics/project-management/) · [Rendering](https://earth.google.com/studio/docs/making-animations/rendering/) · [Experimental cloud rendering](https://earth.google.com/studio/docs/making-animations/cloud-rendering/) · [Attribution](https://earth.google.com/studio/docs/attribution/)
