# SchemeSaathi · Design package

Open **SchemeSaathi-Walkthrough.html** in a browser for an offline tour. Choose Mobile or Desktop and enable **Show links**. Select Check schemes, advance to Review, then choose a result scenario below Loading. Use the menu to go directly to any page. No login, installation or network is needed for this tour.

## Apply to the existing Figma file

The live file was inaccessible during the final design pass. This package contains a local development plugin for Figma Desktop. It has passed a syntax check, but has not run in Figma. It needs no network access. The code is included for inspection.

1. Extract the zip. Open [SchemeSaathi](https://www.figma.com/design/QwCIPFQbOfkLHWuHE65ML4/SchemeSaathi-%E2%80%94-Government-Benefits-Agent) in Figma Desktop and select the original design page. Save a named version before applying edits.
2. Under Plugins → Development, choose Import plugin from manifest and select **desktop-import/manifest.json**. If the editor needs an assigned development ID, create a local Figma Design plugin, retain its generated ID in the included manifest and point its main entry to the supplied code.js.
3. Run **SchemeSaathi local handoff** from Development. Read the scan before choosing **Organize and link screens**. It matches screens by dimensions and distinctive text, including frames accidentally nested in another screen. It expects the 13 desktop references and the three existing phone views. If a mobile layout already exists, it should appear in the existing count. If the summary looks wrong, close before applying. Unrecognized phone frames or missing baseline screens can block the import to prevent duplicates.
4. A normal first run with the baseline intact lists ten new mobile frames. The operation keeps existing artwork, moves recognized full-screen frames onto the current page, arranges the two size groups, adds mobile layers and attempts native links. Extra copies go below the main board for inspection. No frames are deliberately discarded. Local SVG corrections are more extensive than the in-place adjustments to earlier artwork.
5. Check the completion summary for unresolved items. If an operation failed partway through, close the plugin and undo the import before retrying. Use Shift+1 for the overall board and Shift+2 for each selected frame. Check the header, Review actions, result buttons and text bounds in particular. The source package and a live file can differ.
6. Present both Home starts and follow the guided and search paths. Check guest entry, reset, Back, Skip, Edit, source status and retry. Test empty and error via the alternate starts. If the editor rejects an interaction or a starting point, use the Prototype panel with the destinations in REACT_HANDOFF.md. In the native demo, Loading should advance automatically after 1.5 seconds. Alternate starts remain available for failures. The example detail screen illustrates just one record.

## Pass the designs to Codex

Keep this folder with the project. The current SchemeSaathi client is a responsive React and TypeScript web app. Use **REACT_HANDOFF.md** for the implemented screen map and decisions. The SVGs and offline walkthrough are references for layout and behavior, not application code. The earlier Rust prompt is retained as a historical file and does not describe the current client.

## Source files

The ten new phone screens come from mobile.py. The navigation rectangles in flow.py are shared by the walkthrough and the editor plugin. Run python figma-templates/package.py to regenerate code.js and the walkthrough after changing the sources. The desktop reference generator build_workflows.py only owns a subset of the desktop SVGs. Individual designs can be viewed without running Python.
