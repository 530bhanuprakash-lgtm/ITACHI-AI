using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
[assembly: AssemblyCompany("A. Bhanu Prakash")]
[assembly: AssemblyProduct("ITACHI")]
[assembly: AssemblyVersion("2.1.1.0")]
class Start {
    static void Main() {
        var dir = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "app");
        Process.Start(new ProcessStartInfo(Path.Combine(dir, "ItachiSpatial.exe")) { WorkingDirectory = dir });
    }
}
