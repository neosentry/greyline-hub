namespace GreylineHub.Win;

internal static class HubLocations
{
    public const int DefaultPort = 8754;

    public static string InstallDir()
    {
        var path = Environment.ProcessPath ?? Application.ExecutablePath;
        return Path.GetDirectoryName(path) ?? AppContext.BaseDirectory;
    }

    public static string ConfigPath()
    {
        return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "GreylineHub", "config.json");
    }

    public static int Port()
    {
        try
        {
            var text = File.ReadAllText(ConfigPath());
            var match = System.Text.RegularExpressions.Regex.Match(text, "\"port\"\\s*:\\s*(\\d+)");
            if (match.Success && int.TryParse(match.Groups[1].Value, out var port) && port > 0 && port < 65536)
            {
                return port;
            }
        }
        catch (IOException)
        {
        }
        catch (UnauthorizedAccessException)
        {
        }
        return DefaultPort;
    }

    public static string DashboardUrl() => $"http://127.0.0.1:{Port()}/";

    public static string ConfigUrl() => $"http://127.0.0.1:{Port()}/config/";

    public static void Open(string url)
    {
        System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(url) { UseShellExecute = true });
    }
}
