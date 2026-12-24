# ITACHI AI · Windows Spatial Edition

ITACHI is a desktop assistant for Windows 10 and 11 x64. Talk or type in English, Hindi or Hinglish to plan your day, find files, control apps and explore a topic without leaving your desktop.

**[Download the Windows installer](https://github.com/530bhanuprakash-lgtm/ITACHI-AI/releases/latest/download/ITACHI-Setup.exe)** · [Portable ZIP](https://github.com/530bhanuprakash-lgtm/ITACHI-AI/releases/latest/download/ITACHI-Portable.zip) · [Release notes and checksums](https://github.com/530bhanuprakash-lgtm/ITACHI-AI/releases/latest)

**Need to quit?** Press **Ctrl+Shift+A** or say or type **go to sleep**. This closes ITACHI and its background service. Your computer stays awake and your data stays saved. Reopen ITACHI from the Start menu or the portable folder.

![ITACHI desktop cockpit showing example data](native/docs/images/cockpit.jpg)

## Get started

1. Run **ITACHI-Setup.exe** or extract the entire portable ZIP and open **ITACHI.exe**. Keep the supporting folders together. The Windows build is unsigned and includes the .NET runtime.
2. Press **Ctrl+Alt+Z** to open **Settings → Start**. Choose **Change** if an AI is already active. Review **Permissions** before enabling computer control or connecting accounts.
3. Press **Ctrl+Alt+Space**, type **Who created you?** and press **Enter**. This works without an AI key. Try **Ctrl+Alt+V** after configuring voice and allowing microphone access.
4. To keep ITACHI closed after signing in again, turn off **Start with Windows** on the Start page. Quitting preserves your startup preference.

## Open, close and reopen Settings

Press **Ctrl+Alt+Z** to return to **Settings → Start**. Press it again while Start is active to close Settings. A minimized window comes back, and a different settings page returns to Start.

- **Done** or **Esc** closes Settings without quitting ITACHI. On Start, **Enter** also closes the window when no field or button is focused.
- In an API key field, press **Enter** to submit the key. Wait for confirmation before closing. Use **Permissions** to review access.
- The installer adds **ITACHI Settings** to the Start menu and optionally the desktop. Its Windows shortcut can start ITACHI after a full quit. If Windows reserves the keys, open the shortcut directly.
- Portable users can double-click **OpenSettings.exe** in the extracted folder. The portable hotkey requires ITACHI to be running.

## Keyboard shortcuts

Except for the installed Settings shortcut, ITACHI must be running. Another app can reserve a shortcut first.

| Shortcut | Action |
| --- | --- |
| **Ctrl+Shift+A** | Fully quit ITACHI, including Settings and the local service. |
| **Ctrl+Alt+Z** | Open or restore Start for API keys, voice and permissions. Press again on the active Start page to close Settings. |
| **Ctrl+Fn+Z** | Inside ITACHI’s typing box, opens setup if your keyboard sends Ctrl+Z. Fn is keyboard-dependent. Use Ctrl+Alt+Z from other apps. |
| **Ctrl+Alt+H** | Show or hide the cockpit. ITACHI keeps running. |
| **Ctrl+Alt+P** | Toggle Controls for panels, sounds, appearance, wake listening and Close. |
| **Ctrl+Alt+Space** | Open or close the typing box. If unavailable at startup, ITACHI tries **Ctrl+Alt+I**. |
| **Ctrl+Alt+V** | Start or stop a voice conversation. |
| **Ctrl+Alt+X** | Dismiss panels and stop speaking while keeping ITACHI available. |
| **Ctrl+Alt+Y** / **Ctrl+Alt+N** | Approve or decline a pending request. |
| **Ctrl+Alt+End** | Emergency stop. Type **resume** to allow actions again. |

In the typing box, **Enter** sends, **Esc** cancels, **↑ / ↓** recall commands, **Home / End** jump to either end, **Ctrl+V** pastes and **Ctrl+Z** opens setup. Undo in other apps is unchanged.

## What you can ask

| Goal | Example |
| --- | --- |
| Plan the day | “What's my plan today?” |
| Add work | “Add a task: edit the video by Friday” |
| Save a preference | “Remember that I film on Sundays” |
| Search local files | “Find my invoice” |
| Launch an app | “Open Notepad” |
| Control playback | “Next track” or “Rewind 10 seconds” |
| Learn with visuals | “Explain black holes visually” |
| Review configuration | “Settings” |
| End a conversation | “Stop listening” |
| Exit the whole app | “Go to sleep”, “Quit ITACHI” or “Exit ITACHI” |

Use the exit phrase on its own. Once ITACHI has quit, it cannot hear a wake word, deliver reminders or run background tasks until reopened.

## AI, voice and privacy

**AI and Offline.** Choose Gemini, OpenAI, Claude, OpenRouter, Groq or an OpenAI-compatible endpoint in Settings. Bring your own key. Provider charges and limits depend on your account. Local speech and reasoning require additional model downloads. Check **Offline** for NVIDIA and runtime requirements.

**Connections.** The [integration guide](native/docs/INTEGRATIONS.md) covers account setup, browser integration and phone access. Research, live information and connected services may require internet access. Review requested actions before approving them.

**Your data.** The installed and portable versions share `%LOCALAPPDATA%\ITACHI\Spatial` under your Windows account. Back it up while ITACHI is closed. Keys are encrypted for your Windows account. Online requests send information to the selected provider. See [Security](native/docs/SECURITY.md) for permission boundaries.

| Research with sources | Deep focus |
| --- | --- |
| ![Research example](native/docs/images/research.jpg) | ![Deep focus example](native/docs/images/deep-focus.jpg) |

## Freefall Computer-Use Integration

The full open-source **Freefall** repository ([walidboulanouar/freefall](https://github.com/walidboulanouar/freefall), MIT License) is included in [`vendor/freefall`](vendor/freefall) and connected to ITACHI Spatial through a non-invasive bridge in [`bridges/freefall`](bridges/freefall). Neither ITACHI's existing code nor Freefall's upstream source is modified.

### Install & Run
1. Make sure **Python 3.12+** is installed (and optionally [uv](https://docs.astral.sh/uv/) for faster installs).
2. Double-click **`Start_ITACHI_Freefall.bat`** (on first run it automatically creates `vendor/freefall/.venv` and installs all pinned Freefall dependencies), **or** run setup manually:
   ```powershell
   powershell -ExecutionPolicy Bypass -File bridges\freefall\setup.ps1
   ```
3. Launch with custom options when needed:
   ```powershell
   powershell -ExecutionPolicy Bypass -File bridges\freefall\start_all.ps1 -Provider gemini:gemini-2.5-flash -Mode dry-run -Eye sharingan
   ```
   Every Freefall command also runs directly from `vendor\freefall\.venv\Scripts\freefall.exe` (e.g. `doctor`, `run`, `serve`, `mcp`). See [`bridges/freefall/README.md`](bridges/freefall/README.md) for details and safety defaults.

## Build and credits

Double-click **Build_EXE.bat** with the .NET 10 SDK, Git for Windows, Python 3.12 and Inno Setup 6 installed. The build downloads dependencies and writes the installer, portable folder, ZIP and checksums to **EXE**. Successful release builds on `main` update the public links above.

**Spatial edition by A. Bhanu Prakash**, a second-year B.Tech student in Electronics and Communication from Hyderabad, Telangana.

Based on the [original ITACHI project](https://github.com/techgptoffical/ITACHI). See the [MIT license](native/LICENSE), [project notice](native/NOTICE.md) and [third-party licenses](native/docs/THIRD_PARTY_LICENSES.md). The active Windows source is in [native/src](native/src). The earlier React and Python implementation uses separate data.
