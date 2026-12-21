using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
class OpenSettings {
    [STAThread] static void Main() {
        var root = AppDomain.CurrentDomain.BaseDirectory;
        var app = Path.Combine(root, "app");
        var view = Path.Combine(app, "ItachiSpatial.exe");
        var settings = Path.Combine(app, "ItachiSettings.exe");
        if (!File.Exists(settings) || !File.Exists(view)) {
            MessageBox.Show("Install ITACHI first.", "ITACHI Settings");
            return;
        }
        bool running = false;
        foreach (var process in Process.GetProcessesByName("ItachiSpatial")) {
            using (process) {
                try { if (String.Equals(process.MainModule.FileName, view, StringComparison.OrdinalIgnoreCase)) running = true; }
                catch (InvalidOperationException) { }
                catch (System.ComponentModel.Win32Exception) { }
            }
        }
        if (Process.GetProcessesByName("ItachiCore").Length == 0)
            Process.Start(new ProcessStartInfo(Path.Combine(app, "ItachiCore.exe")) { WorkingDirectory = app });
        if (!running) Process.Start(new ProcessStartInfo(Path.Combine(root, "ITACHI.exe")) { WorkingDirectory = root });
        Process.Start(new ProcessStartInfo(settings, "Toggle") { WorkingDirectory = app });
    }
}
