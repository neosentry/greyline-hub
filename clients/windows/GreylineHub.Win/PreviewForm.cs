namespace GreylineHub.Win;

/// <summary>
/// The Control Panel preview (/p) is a tiny child window. A static card is more
/// reliable there than starting WebView2 inside a window the shell destroys.
/// </summary>
internal sealed class PreviewForm : Form
{
    private readonly IntPtr _parent;
    private readonly System.Windows.Forms.Timer _watch;

    public PreviewForm(IntPtr parent)
    {
        _parent = parent;
        FormBorderStyle = FormBorderStyle.None;
        ShowInTaskbar = false;
        StartPosition = FormStartPosition.Manual;
        BackColor = Color.FromArgb(11, 18, 32);
        DoubleBuffered = true;
        _watch = new System.Windows.Forms.Timer { Interval = 200 };
        _watch.Tick += (_, _) =>
        {
            if (_parent != IntPtr.Zero && !NativeMethods.IsWindow(_parent))
            {
                Close();
            }
        };
        Load += OnLoad;
        Paint += OnPaint;
    }

    private void OnLoad(object? sender, EventArgs e)
    {
        if (_parent == IntPtr.Zero || !NativeMethods.IsWindow(_parent))
        {
            ClientSize = new Size(240, 160);
            return;
        }
        NativeMethods.SetParent(Handle, _parent);
        var style = NativeMethods.GetWindowLong(Handle, NativeMethods.GwlStyle);
        NativeMethods.SetWindowLong(Handle, NativeMethods.GwlStyle, (style | NativeMethods.WsChild) & ~NativeMethods.WsPopup);
        if (NativeMethods.GetClientRect(_parent, out var rect))
        {
            Location = Point.Empty;
            Size = new Size(Math.Max(1, rect.Right - rect.Left), Math.Max(1, rect.Bottom - rect.Top));
        }
        _watch.Start();
    }

    private void OnPaint(object? sender, PaintEventArgs e)
    {
        var g = e.Graphics;
        using var accent = new SolidBrush(Color.FromArgb(159, 211, 255));
        using var dim = new SolidBrush(Color.FromArgb(139, 155, 176));
        using var titleFont = new Font("Segoe UI", Math.Max(9f, Height / 12f), FontStyle.Bold);
        using var bodyFont = new Font("Segoe UI", Math.Max(8f, Height / 16f));
        g.DrawString("GREYLINE HUB", titleFont, accent, 12, 12);
        g.DrawString(HubLocations.DashboardUrl(), bodyFont, dim, 12, 12 + titleFont.Height + 6);
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            _watch.Dispose();
        }
        base.Dispose(disposing);
    }
}
