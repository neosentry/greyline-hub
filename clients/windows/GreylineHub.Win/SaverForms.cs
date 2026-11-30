using Microsoft.Web.WebView2.WinForms;

namespace GreylineHub.Win;

internal sealed class SaverContext : ApplicationContext
{
    private readonly List<Form> _forms = new();
    private readonly SaverInput _input = new();
    private bool _closing;

    public SaverContext()
    {
        _input.ExitRequested += CloseAll;
        foreach (var screen in Screen.AllScreens)
        {
            Form form = screen.Primary
                ? new DashboardForm(screen, _input)
                : new BlankForm(screen, _input);
            form.FormClosed += (_, _) => CloseAll();
            _forms.Add(form);
        }
        foreach (var form in _forms)
        {
            form.Show();
        }
        _input.ArmSoon();
    }

    private void CloseAll()
    {
        if (_closing)
        {
            return;
        }
        _closing = true;
        _input.ExitRequested -= CloseAll;
        foreach (var form in _forms.ToArray())
        {
            if (!form.IsDisposed)
            {
                form.Close();
            }
        }
        ExitThread();
    }
}

internal sealed class SaverInput
{
    private readonly System.Windows.Forms.Timer _timer = new() { Interval = 80 };
    private Point _origin;
    private bool _armed;

    public event Action? ExitRequested;

    public SaverInput()
    {
        _timer.Tick += (_, _) =>
        {
            if (!_armed)
            {
                _origin = Cursor.Position;
                return;
            }
            var now = Cursor.Position;
            if (Math.Abs(now.X - _origin.X) + Math.Abs(now.Y - _origin.Y) > 12)
            {
                RequestExit();
            }
        };
    }

    public void ArmSoon()
    {
        _origin = Cursor.Position;
        var delay = new System.Windows.Forms.Timer { Interval = 800 };
        delay.Tick += (_, _) =>
        {
            delay.Stop();
            delay.Dispose();
            _origin = Cursor.Position;
            _armed = true;
            _timer.Start();
        };
        delay.Start();
    }

    public void RequestExit()
    {
        if (_armed)
        {
            ExitRequested?.Invoke();
        }
    }

    public void Attach(Form form)
    {
        form.KeyDown += (_, _) => RequestExit();
        form.MouseDown += (_, _) => RequestExit();
    }
}

internal class BlankForm : Form
{
    public BlankForm(Screen screen, SaverInput input)
    {
        Configure(screen);
        input.Attach(this);
        BackColor = Color.Black;
    }

    protected void Configure(Screen screen)
    {
        FormBorderStyle = FormBorderStyle.None;
        ShowInTaskbar = false;
        StartPosition = FormStartPosition.Manual;
        Bounds = screen.Bounds;
        TopMost = true;
        KeyPreview = true;
        Cursor.Hide();
    }

    protected override CreateParams CreateParams
    {
        get
        {
            var cp = base.CreateParams;
            cp.ExStyle |= 0x00000008; // WS_EX_TOPMOST
            return cp;
        }
    }
}

internal sealed class DashboardForm : BlankForm
{
    private readonly Label _message;
    private readonly WebView2 _web;

    public DashboardForm(Screen screen, SaverInput input) : base(screen, input)
    {
        BackColor = Color.FromArgb(5, 7, 13);
        _message = new Label
        {
            Dock = DockStyle.Fill,
            TextAlign = ContentAlignment.MiddleCenter,
            ForeColor = Color.FromArgb(232, 238, 245),
            Font = new Font("Segoe UI", 18f),
            Text = "Greyline Hub\n" + HubLocations.DashboardUrl(),
        };
        _web = new WebView2 { Dock = DockStyle.Fill, Visible = false };
        Controls.Add(_web);
        Controls.Add(_message);
        Shown += async (_, _) => await LoadPageAsync(input);
    }

    private async Task LoadPageAsync(SaverInput input)
    {
        try
        {
            // The saver sometimes runs on the secure desktop. Software rendering is more likely to show up there.
            Environment.SetEnvironmentVariable(
                "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS",
                "--disable-gpu --disable-gpu-compositing");
            var folder = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "GreylineHub",
                "WebView2");
            Directory.CreateDirectory(folder);
            var env = await Microsoft.Web.WebView2.Core.CoreWebView2Environment.CreateAsync(null, folder);
            await _web.EnsureCoreWebView2Async(env);
            var core = _web.CoreWebView2;
            core.Settings.AreDefaultContextMenusEnabled = false;
            core.Settings.AreDevToolsEnabled = false;
            core.Settings.IsStatusBarEnabled = false;
            core.Settings.IsZoomControlEnabled = false;
            await core.AddScriptToExecuteOnDocumentCreatedAsync(
                "document.addEventListener('keydown',function(){chrome.webview.postMessage('exit');},true);" +
                "document.addEventListener('mousedown',function(){chrome.webview.postMessage('exit');},true);");
            core.WebMessageReceived += (_, _) => input.RequestExit();
            core.NavigationCompleted += (_, e) =>
            {
                if (e.IsSuccess)
                {
                    _message.Visible = false;
                    _web.Visible = true;
                    _web.BringToFront();
                }
                else
                {
                    _message.Text = "Greyline Hub server is not running.\n" + HubLocations.DashboardUrl();
                }
            };
            core.Navigate(HubLocations.DashboardUrl());
        }
        catch (Exception ex)
        {
            _message.Text =
                "Greyline Hub could not open the dashboard.\n" +
                HubLocations.DashboardUrl() + "\n\n" +
                "Install the Microsoft Edge WebView2 Runtime if it is missing.\n\n" +
                ex.Message;
        }
    }
}
