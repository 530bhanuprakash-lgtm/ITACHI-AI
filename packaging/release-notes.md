**What's new in 2.1.5 — Freefall Computer-Use Integration** — Full upstream Freefall (`walidboulanouar/freefall`, v0.3.1, MIT License) is now included in `vendor/freefall` alongside a non-invasive bridge in `bridges/freefall` and one-click launcher `Start_ITACHI_Freefall.bat` (`bridges/freefall/setup.ps1` auto-configures `vendor/freefall/.venv`). Neither ITACHI's existing code nor Freefall's upstream source is modified; Freefall pointer/action targets render through ITACHI's own Dart pointer and Oculus eye gaze.

**Settings shortcuts** — Press Ctrl+Alt+Z to open Start, press again to close it, or choose Done. The installer adds an ITACHI Settings shortcut. Portable users can launch OpenSettings.exe. Enter submits an API key while its field has focus.

**Ctrl+Shift+A** or **go to sleep** exits ITACHI, including its settings and local service. Open ITACHI again to resume. Use **stop listening** to end only the conversation.

Press **Ctrl+Alt+Z** while ITACHI is running to reopen Settings → Start for API keys and permissions. The shortcut restores minimized settings. In ITACHI's typing box you can also use Ctrl+Z.

ITACHI Spatial for Windows x64, adapted by **A. Bhanu Prakash**, a second-year B.Tech student in Electronics and Communication from Hyderabad, Telangana.

Download **ITACHI-Setup.exe** or extract **ITACHI-Portable.zip** and run **ITACHI.exe**. Ask “Who created you?” or open Settings → About.

This edition uses a separate data folder. Previous Python records remain in place. Large optional AI models require downloads and online providers require personal setup. This build is unsigned. Windows may block untrusted applications.
