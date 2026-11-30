using System.Diagnostics;

namespace GreylineHub.Win;

internal static class ServerControl
{
    public static void Restart()
    {
        if (StopScheduledTask())
        {
            StartScheduledTask();
            return;
        }
        StopPidFile();
        StartPython();
    }

    private static bool StopScheduledTask()
    {
        return Run("schtasks.exe", "/End /TN GreylineHub") == 0;
    }

    private static void StartScheduledTask()
    {
        Run("schtasks.exe", "/Run /TN GreylineHub");
    }

    private static void StopPidFile()
    {
        var pidPath = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "GreylineHub",
            "server.pid");
        try
        {
            if (!File.Exists(pidPath))
            {
                return;
            }
            if (int.TryParse(File.ReadAllText(pidPath).Trim(), out var pid))
            {
                Process.GetProcessById(pid).Kill(entireProcessTree: true);
            }
        }
        catch (Exception)
        {
            // The process is already gone, or the pid file is stale.
        }
    }

    private static void StartPython()
    {
        var pythonw = Path.Combine(HubLocations.InstallDir(), "python", "pythonw.exe");
        var app = Path.Combine(HubLocations.InstallDir(), "app");
        if (!File.Exists(pythonw))
        {
            throw new FileNotFoundException("Embedded Python was not found next to Greyline Hub.", pythonw);
        }
        Process.Start(new ProcessStartInfo
        {
            FileName = pythonw,
            Arguments = "-m greyline_hub",
            WorkingDirectory = app,
            UseShellExecute = false,
            CreateNoWindow = true,
        });
    }

    private static int Run(string file, string arguments)
    {
        try
        {
            using var process = Process.Start(new ProcessStartInfo
            {
                FileName = file,
                Arguments = arguments,
                UseShellExecute = false,
                CreateNoWindow = true,
            });
            if (process == null)
            {
                return 1;
            }
            process.WaitForExit(8000);
            return process.ExitCode;
        }
        catch (Exception)
        {
            return 1;
        }
    }
}
