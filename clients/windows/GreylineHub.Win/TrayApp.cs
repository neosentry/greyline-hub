namespace GreylineHub.Win;

internal sealed class TrayApp : ApplicationContext
{
    private readonly NotifyIcon _icon;

    public TrayApp()
    {
        var menu = new ContextMenuStrip();
        menu.Items.Add("Open dashboard", null, (_, _) => HubLocations.Open(HubLocations.DashboardUrl()));
        menu.Items.Add("Open config", null, (_, _) => HubLocations.Open(HubLocations.ConfigUrl()));
        menu.Items.Add("Restart server", null, (_, _) => Restart());
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Quit", null, (_, _) => ExitThread());

        _icon = new NotifyIcon
        {
            Icon = MakeIcon(),
            Visible = true,
            Text = "Greyline Hub",
            ContextMenuStrip = menu,
        };
        _icon.DoubleClick += (_, _) => HubLocations.Open(HubLocations.DashboardUrl());
    }

    private static void Restart()
    {
        try
        {
            ServerControl.Restart();
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "Greyline Hub", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
    }

    private static Icon MakeIcon()
    {
        using var bitmap = new Bitmap(32, 32);
        using (var graphics = Graphics.FromImage(bitmap))
        {
            graphics.Clear(Color.FromArgb(11, 18, 32));
            using var brush = new SolidBrush(Color.FromArgb(159, 211, 255));
            using var font = new Font("Segoe UI", 11f, FontStyle.Bold);
            graphics.DrawString("GL", font, brush, 1, 6);
        }
        return Icon.FromHandle(bitmap.GetHicon());
    }

    protected override void ExitThreadCore()
    {
        _icon.Visible = false;
        _icon.Dispose();
        base.ExitThreadCore();
    }
}
