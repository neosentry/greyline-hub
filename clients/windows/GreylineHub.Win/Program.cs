namespace GreylineHub.Win;

internal static class Program
{
    internal const string TrayMutexName = @"Local\GreylineHubTray";
    internal const string SaverMutexName = @"Local\GreylineHubSaver";

    [STAThread]
    private static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.SetHighDpiMode(HighDpiMode.PerMonitorV2);

        var mode = LaunchMode.Parse(args, IsScreenSaverBinary());
        switch (mode.Kind)
        {
            case LaunchKind.Configure:
                ConfigForm.ShowDialog();
                return;
            case LaunchKind.Preview:
                Application.Run(new PreviewForm(mode.Parent));
                return;
            case LaunchKind.Show:
                using (var gate = new Mutex(true, SaverMutexName, out var ownsSaver))
                {
                    if (!ownsSaver)
                    {
                        return;
                    }
                    Application.Run(new SaverContext());
                    GC.KeepAlive(gate);
                }
                return;
            default:
                using (var gate = new Mutex(true, TrayMutexName, out var ownsTray))
                {
                    if (!ownsTray)
                    {
                        return;
                    }
                    Application.Run(new TrayApp());
                    GC.KeepAlive(gate);
                }
                return;
        }
    }

    private static bool IsScreenSaverBinary()
    {
        var path = Environment.ProcessPath ?? Application.ExecutablePath;
        return path.EndsWith(".scr", StringComparison.OrdinalIgnoreCase);
    }
}

internal enum LaunchKind
{
    Tray,
    Show,
    Preview,
    Configure,
}

internal readonly record struct LaunchMode(LaunchKind Kind, IntPtr Parent)
{
    public static LaunchMode Parse(string[] args, bool screenSaverBinary)
    {
        for (var i = 0; i < args.Length; i++)
        {
            var token = args[i].Trim().Trim('"');
            if (token.Equals("/tray", StringComparison.OrdinalIgnoreCase) || token.Equals("--tray", StringComparison.OrdinalIgnoreCase))
            {
                return new LaunchMode(LaunchKind.Tray, IntPtr.Zero);
            }
            if (token.Equals("/s", StringComparison.OrdinalIgnoreCase) || token.Equals("-s", StringComparison.OrdinalIgnoreCase))
            {
                return new LaunchMode(LaunchKind.Show, IntPtr.Zero);
            }
            if (token.StartsWith("/c", StringComparison.OrdinalIgnoreCase) || token.StartsWith("-c", StringComparison.OrdinalIgnoreCase))
            {
                return new LaunchMode(LaunchKind.Configure, IntPtr.Zero);
            }
            if (token.StartsWith("/p", StringComparison.OrdinalIgnoreCase) || token.StartsWith("-p", StringComparison.OrdinalIgnoreCase))
            {
                var raw = token.Length > 2 && (token[2] == ':' || token[2] == ' ')
                    ? token[3..]
                    : token.Length > 2 ? token[2..] : "";
                if (string.IsNullOrWhiteSpace(raw) && i + 1 < args.Length)
                {
                    raw = args[++i];
                }
                _ = long.TryParse(raw.Trim(), out var value);
                return new LaunchMode(LaunchKind.Preview, new IntPtr(value));
            }
        }
        // A double-clicked .scr has no switch. Microsoft's screensaver contract treats that as settings.
        return new LaunchMode(screenSaverBinary ? LaunchKind.Configure : LaunchKind.Tray, IntPtr.Zero);
    }
}
