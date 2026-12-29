using System.Diagnostics;
using System.Net;
using Microsoft.Win32;

namespace TemuWMSLauncher;

internal static class Program
{
    private const string WmsUrl =
        "https://work-eu.logisticsmngmt.com/wms/ship/s/out-mgt/collect-work-board";

    [STAThread]
    private static void Main()
    {
        ApplicationConfiguration.Initialize();
        Application.Run(new MainForm());
    }

    internal static string? FindChrome()
    {
        string[] candidates =
        {
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
                "Google", "Chrome", "Application", "chrome.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
                "Google", "Chrome", "Application", "chrome.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "Google", "Chrome", "Application", "chrome.exe")
        };

        foreach (var candidate in candidates)
            if (File.Exists(candidate)) return candidate;

        try
        {
            using var key = Registry.LocalMachine.OpenSubKey(
                @"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe");
            var registered = key?.GetValue(null) as string;
            if (!string.IsNullOrWhiteSpace(registered) && File.Exists(registered))
                return registered;
        }
        catch { }

        return null;
    }

    internal static void OpenWms(bool appWindow)
    {
        var chrome = FindChrome();
        if (chrome is not null)
        {
            var args = appWindow ? $"--app=\"{WmsUrl}\"" : $"--new-window \"{WmsUrl}\"";
            Process.Start(new ProcessStartInfo(chrome, args) { UseShellExecute = false });
            return;
        }

        Process.Start(new ProcessStartInfo(WmsUrl) { UseShellExecute = true });
    }

    internal static async Task<string> CheckEndpointAsync()
    {
        try
        {
            using var handler = new HttpClientHandler
            {
                AllowAutoRedirect = true,
                UseCookies = false
            };
            using var client = new HttpClient(handler) { Timeout = TimeSpan.FromSeconds(12) };
            using var response = await client.GetAsync(WmsUrl, HttpCompletionOption.ResponseHeadersRead);
            return $"Ответ веб-адреса: HTTP {(int)response.StatusCode} {response.ReasonPhrase}. " +
                   $"Конечный адрес: {response.RequestMessage?.RequestUri?.Host}. " +
                   "Это проверка доступности веб-страницы, а не авторизации или внутренних API.";
        }
        catch (TaskCanceledException)
        {
            return "Проверка прервана по тайм-ауту (12 секунд). Возможны проблемы сети, прокси или удалённого сервера.";
        }
        catch (HttpRequestException ex)
        {
            return "Не удалось получить ответ от веб-адреса: " + ex.Message;
        }
        catch (Exception ex)
        {
            return "Ошибка проверки: " + ex.Message;
        }
    }
}

internal sealed class MainForm : Form
{
    private readonly Label _status;
    private readonly Button _check;
    private readonly string _version = "1.0.0";

    public MainForm()
    {
        Text = "Temu WMS";
        Width = 620;
        Height = 390;
        MinimumSize = new Size(560, 350);
        StartPosition = FormStartPosition.CenterScreen;
        Font = new Font("Segoe UI", 10);
        BackColor = Color.FromArgb(245, 247, 250);

        var header = new Panel { Dock = DockStyle.Top, Height = 92, BackColor = Color.FromArgb(24, 43, 69) };
        var title = new Label
        {
            Text = "TEMU WMS",
            ForeColor = Color.White,
            Font = new Font("Segoe UI", 22, FontStyle.Bold),
            AutoSize = true,
            Location = new Point(24, 14)
        };
        var subtitle = new Label
        {
            Text = "Warehouse Management · Collect Work Board",
            ForeColor = Color.FromArgb(210, 220, 232),
            AutoSize = true,
            Location = new Point(27, 56)
        };
        header.Controls.Add(title);
        header.Controls.Add(subtitle);
        Controls.Add(header);

        var open = new Button
        {
            Text = "Открыть WMS в Google Chrome",
            Dock = DockStyle.Top,
            Height = 52,
            BackColor = Color.FromArgb(35, 105, 190),
            ForeColor = Color.White,
            FlatStyle = FlatStyle.Flat,
            Font = new Font("Segoe UI", 11, FontStyle.Bold),
            Margin = new Padding(0, 0, 0, 12)
        };
        open.FlatAppearance.BorderSize = 0;
        open.Click += (_, _) => OpenSafely(true);

        var browser = new Button
        {
            Text = "Открыть в обычном окне Chrome",
            Dock = DockStyle.Top,
            Height = 42,
            FlatStyle = FlatStyle.Flat
        };
        browser.Click += (_, _) => OpenSafely(false);

        _check = new Button
        {
            Text = "Проверить доступность WMS",
            Dock = DockStyle.Top,
            Height = 42,
            FlatStyle = FlatStyle.Flat
        };
        _check.Click += async (_, _) => await CheckAsync();

        _status = new Label
        {
            Text = "Готово к запуску. Для работы требуется корпоративная учётная запись WMS.",
            Dock = DockStyle.Fill,
            Padding = new Padding(4, 12, 4, 4),
            ForeColor = Color.FromArgb(55, 65, 81),
            AutoEllipsis = true
        };

        var body = new Panel { Dock = DockStyle.Fill, Padding = new Padding(24, 20, 24, 12) };
        body.Controls.Add(_status);
        body.Controls.Add(_check);
        body.Controls.Add(browser);
        body.Controls.Add(open);
        Controls.Add(body);
        body.BringToFront();

        var footer = new Label
        {
            Text = $"Версия {_version} · Официальный адрес work-eu.logisticsmngmt.com",
            Dock = DockStyle.Bottom,
            Height = 28,
            TextAlign = ContentAlignment.MiddleCenter,
            ForeColor = Color.Gray,
            Font = new Font("Segoe UI", 8)
        };
        Controls.Add(footer);
    }

    private void OpenSafely(bool appWindow)
    {
        try
        {
            Program.OpenWms(appWindow);
            _status.Text = "WMS передана Google Chrome. Авторизуйтесь корпоративной учётной записью, если потребуется.";
        }
        catch (Exception ex)
        {
            MessageBox.Show(this, ex.Message, "Не удалось открыть WMS",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private async Task CheckAsync()
    {
        _check.Enabled = false;
        _status.Text = "Проверяем веб-адрес WMS…";
        try { _status.Text = await Program.CheckEndpointAsync(); }
        finally { _check.Enabled = true; }
    }
}
