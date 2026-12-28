# Shape Studio

Shape Studio previews collision shapes for Stormworks: Build and Rescue vehicles. It can reorder blocks to reduce the number of shapes and remove redundant rotations and mirror flags. Changes are saved to a separate XML file.

The interface is available in English and Russian.

## Quick start

1. Extract the release archive and run `ShapeStudio.exe` on Windows or `./ShapeStudio` on Linux. Prebuilt versions do not require Python.
2. Click **Open in browser**. Use a browser with WebGL 2 support. If the game isn't detected, click **Stormworks folder** and select the game directory or its `rom/data/definitions` subdirectory.
3. Drag a vehicle XML file into the browser or click **Open XML**. On Windows, vehicles are stored in `%APPDATA%\Stormworks\data\vehicles`. Clear **Whole vehicle** to work on a single body.
4. In **Blocks**, review the proposed rotation and mirror changes. Enable **Pipes** to include exposed and enclosed pipes. Click **Apply** to include them in the saved copy.
5. In **F2 shapes**, choose a symmetry axis and run the optimizer. Compare the results using **Before** and **After**.
6. Click **Save a copy** and spawn the saved vehicle in Stormworks to check the result.

Enable **Load bodies with missing definitions** below the body selector to inspect vehicles with missing parts. Translucent red cubes mark the XML positions of those parts. Click a warning in the log to inspect the component. Its XML stays intact during cleanup and reordering. F2 estimates exclude its unknown collision shape.

In **Blocks**, use **Shape and collision** to compare translucent XML-transformed cubes, wedges and pyramids with their solid collision cells. Choose **Block shape** or **Collisions** to separate the layers. For stretched equipment, the viewer reads the static mesh from the game folder. Missing or unsupported meshes fall back to collision cells. Slices show cells only. Select a block and check **Isolate block** to inspect it on its own.

Open **Log** below the viewport to filter events and save visible entries. Click a component warning for the current XML to inspect its cell. Drag the borders of the side panels or the open log to resize them. Double-click a border to reset it.

When a transformed slope fails the standard plane test, the preview estimates its cut from the matrix or uses a grid approximation. The log lists affected components. F2 predictions for these bodies may differ in game. Loading a vehicle leaves its XML unchanged.

Use **Blocks > Component filter** to select types. The inspector can highlight a type or limit the preview to a block, a pair or a type. **Clear selection** keeps the type filter.

Compact robotic, velocity and power pivots are experimental. Select **Whole vehicle**, disable **Safety mode** for this vehicle or browser tab, then enable the parent type in the filter. The two halves must match in position and orientation. Automatic cleanup removes pairs of mirror flags and keeps the effective transform. A single mirror is retained to preserve the control direction. Use the inspector to preview 90-degree steps around the shaft. The colored axes show the proposed orientation. Check the motion and control direction in game before replacing the original. Turning safety back on keeps applied edits. Use **Undo cleanup** with the whole vehicle selected to revert them.

The two tools work independently. Click a cell to inspect it, press `F` to fly to it, and press `Esc` to return to the previous view. Hover over a control for help.

Shape Studio runs a local server. Use one browser tab at a time. Closing the tab leaves the server running. To stop it, click **Exit** or close the launcher window.

## Screenshots
<img width="1000" height="603" alt="Снимок экрана 2026-12-28 142342" src="https://github.com/user-attachments/assets/2f5f7ccb-5997-4aa9-b311-6370e1abe848" />
<img width="1000" height="603" alt="Снимок экрана 2026-12-28 142356" src="https://github.com/user-attachments/assets/fde8cc0d-b30c-4aba-b9cf-34b2d1e1c624" />

## Limitations

- The preview uses the vehicle XML and the game's component definitions. Shapes may differ from the in-game F2 view after spawning, especially around slopes and blocks with custom transforms. Bodies appear in their editor positions. Joint movement and damage are not simulated.
- Tool doesn't have support for components from mods (if they not added directly in game folder like usial components).
- For now, "Blocks" section not touching XML-ed components to avoid possible vehicle damage.

## Run and build from source

Run the commands from the project directory. Close the launcher after testing the app to continue with the build.

### Windows (PowerShell)

Install Python 3.12 with Tkinter.

```powershell
python studio.py
python -m pip install -r requirements-build.txt
.\build.cmd
```

Run the built application with `.\dist\ShapeStudio.exe`.

### Linux (Ubuntu 24.04, Bash)

```bash
sudo apt install python3 python3-tk python3-venv binutils
python3 -m venv .venv
source .venv/bin/activate
python3 studio.py
python3 -m pip install -r requirements-build.txt
bash build.sh
```

Run the built application with `./dist/ShapeStudio`. The launcher requires a graphical desktop session.

### Tests

Run `python -B -m unittest -v`. Tests that require Stormworks component definitions are skipped if the game folder hasn't been configured or detected.

## License

[GNU AGPLv3](LICENSE).
