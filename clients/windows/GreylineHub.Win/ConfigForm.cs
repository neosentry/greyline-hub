namespace GreylineHub.Win;

internal sealed class ConfigForm : Form
{
    private ConfigForm()
    {
        Text = "Greyline Hub";
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(540, 280);
        Font = new Font("Segoe UI", 10f);
        BackColor = Color.FromArgb(11, 18, 32);
        ForeColor = Color.FromArgb(232, 238, 245);

        var title = new Label
        {
            AutoSize = false,
            Bounds = new Rectangle(24, 18, 472, 28),
            Text = "Greyline Hub settings",
            Font = new Font("Segoe UI", 14f, FontStyle.Bold),
            ForeColor = Color.FromArgb(159, 211, 255),
        };
        var body = new Label
        {
            AutoSize = false,
            Bounds = new Rectangle(24, 54, 492, 150),
            Text =
                "Settings are on the config page. Open it in a browser. The local server must be running. " +
                "That page changes the station, the panels, and the server.\n\n" +
                HubLocations.ConfigUrl() + "\n\n" +
                "The screen saver shows the dashboard full screen on the primary monitor and blacks out the others.",
            ForeColor = Color.FromArgb(232, 238, 245),
        };
        var open = new Button
        {
            Text = "Open config in browser",
            Bounds = new Rectangle(24, 224, 210, 34),
            FlatStyle = FlatStyle.Flat,
            BackColor = Color.FromArgb(34, 53, 82),
            ForeColor = Color.FromArgb(232, 238, 245),
        };
        open.Click += (_, _) =>
        {
            try
            {
                HubLocations.Open(HubLocations.ConfigUrl());
            }
            catch (Exception ex)
            {
                MessageBox.Show(this, ex.Message, "Greyline Hub", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        };
        var close = new Button
        {
            Text = "Close",
            Bounds = new Rectangle(416, 224, 100, 34),
            DialogResult = DialogResult.Cancel,
            FlatStyle = FlatStyle.Flat,
            BackColor = Color.FromArgb(20, 28, 44),
            ForeColor = Color.FromArgb(232, 238, 245),
        };
        AcceptButton = open;
        CancelButton = close;
        Controls.AddRange(new Control[] { title, body, open, close });
    }

    public static void ShowDialog()
    {
        using var form = new ConfigForm();
        form.ShowDialog();
    }
}
