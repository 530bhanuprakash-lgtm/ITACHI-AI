using System;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Text;
using Microsoft.Win32.SafeHandles;

// Run from Setup's private temporary directory even during a partial installation.
class CloseItachi {
    [DllImport("kernel32.dll")]
    static extern bool GetNamedPipeServerProcessId(SafePipeHandle pipe, out int pid);

    static int Main(string[] args) {
        string target = Path.GetFullPath(Path.Combine(args[0], "app", "ItachiCore.exe"));
        foreach (var core in Process.GetProcessesByName("ItachiCore")) {
            using (core) {
                try {
                    if (core.SessionId != Process.GetCurrentProcess().SessionId ||
                        !String.Equals(core.MainModule.FileName, target, StringComparison.OrdinalIgnoreCase)) continue;
                    using (var pipe = new NamedPipeClientStream(".", Environment.GetEnvironmentVariable("ITACHI_PIPE") ?? "itachi-core", PipeDirection.InOut)) {
                        pipe.Connect(3000);
                        int pid;
                        if (!GetNamedPipeServerProcessId(pipe.SafePipeHandle, out pid) || pid != core.Id) return 2;
                        var request = Encoding.UTF8.GetBytes("{\"id\":\"setup\",\"method\":\"quit\",\"params\":{}}\n");
                        pipe.Write(request, 0, request.Length);
                        if (!core.WaitForExit(15000)) return 3;
                    }
                } catch (Exception) {
                    if (!core.HasExited) return 4;
                }
            }
        }
        return 0;
    }
}
