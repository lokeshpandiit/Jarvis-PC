using System.Collections.ObjectModel;
using System.IO;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Effects;
using System.Windows.Threading;
using Microsoft.Win32;

namespace LxH.Notch;

public partial class MainWindow : Window
{
    private readonly string _dataDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "LxH Notch");
    private readonly ObservableCollection<string> _files = new();
    private readonly ObservableCollection<string> _clips = new();
    private readonly DispatcherTimer _clockTimer = new() { Interval = TimeSpan.FromSeconds(1) };
    private readonly DispatcherTimer _blinkTimer = new();
    private readonly DispatcherTimer _clipboardTimer = new() { Interval = TimeSpan.FromMilliseconds(900) };
    private readonly DispatcherTimer _focusTimer = new() { Interval = TimeSpan.FromSeconds(1) };
    private readonly DispatcherTimer _collapseTimer = new() { Interval = TimeSpan.FromMilliseconds(350) };
    private readonly Random _random = new();
    private AppSettings _settings = new();
    private TimeSpan _focusRemaining = TimeSpan.FromMinutes(25);
    private bool _focusRunning;
    private bool _loadingSettings;
    private bool _expanded;
    private string _lastClipboard = "";

    private string SettingsPath => Path.Combine(_dataDir, "settings.json");
    private string FilesPath => Path.Combine(_dataDir, "file-shelf.json");
    private string NotesPath => Path.Combine(_dataDir, "notes.txt");
    private string ClipboardPath => Path.Combine(_dataDir, "clipboard-history.json");

    public MainWindow()
    {
        InitializeComponent();
        Directory.CreateDirectory(_dataDir);
        FileShelfList.ItemsSource = _files;
        ClipboardList.ItemsSource = _clips;
        _clockTimer.Tick += (_, _) => UpdateClock();
        _blinkTimer.Tick += (_, _) => BlinkEyes();
        _clipboardTimer.Tick += (_, _) => CaptureClipboard();
        _focusTimer.Tick += (_, _) => TickFocus();
        _collapseTimer.Tick += (_, _) => { _collapseTimer.Stop(); if (!IsMouseOver) Collapse(); };
    }

    private void Window_Loaded(object sender, RoutedEventArgs e)
    {
        _settings = LoadSettings();
        _focusRemaining = TimeSpan.FromMinutes(Math.Clamp(_settings.FocusMinutes, 1, 180));
        LoadCollections();
        LoadNotes();
        ApplySettingsToUi();
        UpdateClock();
        _clockTimer.Start();
        _clipboardTimer.Start();
        _blinkTimer.Interval = TimeSpan.FromSeconds(_settings.BlinkIntervalSeconds);
        _blinkTimer.Start();
        Left = Math.Max(0, (SystemParameters.PrimaryScreenWidth - Width) / 2);
        Top = 0;
    }

    private AppSettings LoadSettings()
    {
        try
        {
            if (File.Exists(SettingsPath))
                return JsonSerializer.Deserialize<AppSettings>(File.ReadAllText(SettingsPath)) ?? new AppSettings();
        }
        catch { }
        return new AppSettings();
    }

    private void SaveSettings()
    {
        try { File.WriteAllText(SettingsPath, JsonSerializer.Serialize(_settings, new JsonSerializerOptions { WriteIndented = true })); }
        catch { StatusText.Text = "Could not save settings"; }
    }

    private void LoadCollections()
    {
        try
        {
            if (File.Exists(FilesPath))
                foreach (var path in JsonSerializer.Deserialize<List<string>>(File.ReadAllText(FilesPath)) ?? new())
                    if (File.Exists(path)) _files.Add(path);
        }
        catch { }
        try
        {
            if (File.Exists(ClipboardPath))
                foreach (var value in JsonSerializer.Deserialize<List<string>>(File.ReadAllText(ClipboardPath)) ?? new())
                    _clips.Add(value);
        }
        catch { }
    }

    private void SaveFiles()
    {
        try { File.WriteAllText(FilesPath, JsonSerializer.Serialize(_files)); }
        catch { StatusText.Text = "Could not save File Shelf"; }
    }

    private void SaveClipboard()
    {
        try { File.WriteAllText(ClipboardPath, JsonSerializer.Serialize(_clips)); }
        catch { }
    }

    private void LoadNotes()
    {
        try { if (File.Exists(NotesPath)) NotesBox.Text = File.ReadAllText(NotesPath); }
        catch { }
    }

    private void UpdateClock()
    {
        var now = DateTime.Now;
        ClockText.Text = now.ToString("HH:mm");
        ExpandedClock.Text = now.ToString("ddd, dd MMM  ·  HH:mm");
    }

    private void Shell_MouseEnter(object sender, MouseEventArgs e)
    {
        _collapseTimer.Stop();
        Expand();
    }

    private void Shell_MouseLeave(object sender, MouseEventArgs e)
    {
        if (_expanded) _collapseTimer.Start();
    }

    private void Shell_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
    {
        if (_expanded) Collapse(); else Expand();
    }

    private void Expand()
    {
        if (_expanded) return;
        _expanded = true;
        Width = 690;
        Height = 425;
        Left = Math.Max(0, (SystemParameters.PrimaryScreenWidth - Width) / 2);
        Top = 0;
        CompactView.Visibility = Visibility.Collapsed;
        ExpandedView.Visibility = Visibility.Visible;
    }

    private void Collapse_Click(object sender, RoutedEventArgs e) => Collapse();

    private void Collapse()
    {
        _collapseTimer.Stop();
        _expanded = false;
        ExpandedView.Visibility = Visibility.Collapsed;
        CompactView.Visibility = Visibility.Visible;
        Width = 420;
        Height = 58;
        Left = Math.Max(0, (SystemParameters.PrimaryScreenWidth - Width) / 2);
        Top = 0;
    }

    private void Tab_Click(object sender, RoutedEventArgs e)
    {
        if (sender is not Button button || !int.TryParse(button.Tag?.ToString(), out var tab)) return;
        HomePage.Visibility = tab == 0 ? Visibility.Visible : Visibility.Collapsed;
        FilesPage.Visibility = tab == 1 ? Visibility.Visible : Visibility.Collapsed;
        ClipboardPage.Visibility = tab == 2 ? Visibility.Visible : Visibility.Collapsed;
        FocusPage.Visibility = tab == 3 ? Visibility.Visible : Visibility.Collapsed;
        NotesPage.Visibility = tab == 4 ? Visibility.Visible : Visibility.Collapsed;
        SettingsPage.Visibility = tab == 5 ? Visibility.Visible : Visibility.Collapsed;
        StatusText.Text = new[] { "Home overview", "Temporary File Shelf", "Local clipboard history", "Focus session", "Quick notes", "Personalization" }[tab];
    }

    private void FocusStart_Click(object sender, RoutedEventArgs e)
    {
        _focusRunning = !_focusRunning;
        if (_focusRunning) _focusTimer.Start(); else _focusTimer.Stop();
        FocusToggleButton.Content = _focusRunning ? "Pause" : "Start";
        HomeFocusButton.Content = _focusRunning ? "Pause focus" : "Start focus";
        UpdateFocusDisplay();
    }

    private void FocusReset_Click(object sender, RoutedEventArgs e)
    {
        _focusRunning = false;
        _focusTimer.Stop();
        _focusRemaining = TimeSpan.FromMinutes(Math.Clamp(_settings.FocusMinutes, 1, 180));
        FocusToggleButton.Content = "Start";
        HomeFocusButton.Content = "Start focus";
        UpdateFocusDisplay();
    }

    private void TickFocus()
    {
        if (_focusRemaining > TimeSpan.Zero) _focusRemaining -= TimeSpan.FromSeconds(1);
        if (_focusRemaining <= TimeSpan.Zero)
        {
            _focusRemaining = TimeSpan.Zero;
            _focusRunning = false;
            _focusTimer.Stop();
            FocusToggleButton.Content = "Start";
            HomeFocusButton.Content = "Start focus";
            StatusText.Text = "Focus session complete";
        }
        UpdateFocusDisplay();
    }

    private void UpdateFocusDisplay()
    {
        var value = $"{(int)_focusRemaining.TotalMinutes:00}:{_focusRemaining.Seconds:00}";
        FocusText.Text = value;
        HomeFocusText.Text = value;
    }

    private void AddFiles_Click(object sender, RoutedEventArgs e)
    {
        var picker = new OpenFileDialog { Multiselect = true, Title = "Add files to LxH File Shelf" };
        if (picker.ShowDialog() == true) AddFiles(picker.FileNames);
    }

    private void FileShelf_Drop(object sender, DragEventArgs e)
    {
        if (e.Data.GetDataPresent(DataFormats.FileDrop) && e.Data.GetData(DataFormats.FileDrop) is string[] paths)
            AddFiles(paths);
    }

    private void AddFiles(IEnumerable<string> paths)
    {
        foreach (var path in paths.Where(File.Exists))
            if (!_files.Contains(path)) _files.Add(path);
        SaveFiles();
        StatusText.Text = $"File Shelf · {_files.Count} item(s)";
    }

    private void FileShelf_MouseDoubleClick(object sender, MouseButtonEventArgs e)
    {
        if (FileShelfList.SelectedItem is not string path || !File.Exists(path)) return;
        var data = new DataObject(DataFormats.FileDrop, new[] { path });
        DragDrop.DoDragDrop(FileShelfList, data, DragDropEffects.Copy | DragDropEffects.Move);
    }

    private void CaptureClipboard()
    {
        if (!_settings.ClipboardTracking) return;
        try
        {
            if (!Clipboard.ContainsText()) return;
            var value = Clipboard.GetText();
            if (string.IsNullOrWhiteSpace(value) || value == _lastClipboard) return;
            _lastClipboard = value;
            _clips.Insert(0, value.Length > 120 ? value[..120] + "…" : value);
            while (_clips.Count > 60) _clips.RemoveAt(_clips.Count - 1);
            SaveClipboard();
        }
        catch { }
    }

    private void Clipboard_MouseDoubleClick(object sender, MouseButtonEventArgs e)
    {
        if (ClipboardList.SelectedItem is string value)
        {
            try { Clipboard.SetText(value); StatusText.Text = "Copied from history"; }
            catch { StatusText.Text = "Clipboard is busy"; }
        }
    }

    private void ClearClipboard_Click(object sender, RoutedEventArgs e)
    {
        _clips.Clear();
        SaveClipboard();
        StatusText.Text = "Clipboard history cleared";
    }

    private void SaveNotes_Click(object sender, RoutedEventArgs e)
    {
        try { File.WriteAllText(NotesPath, NotesBox.Text); StatusText.Text = "Notes saved locally"; }
        catch { StatusText.Text = "Could not save notes"; }
    }

    private void Window_MouseMove(object sender, MouseEventArgs e)
    {
        if (!_settings.EyeTracking || !_settings.EyesEnabled || !_expanded) return;
        var point = e.GetPosition(EyesPanel);
        var dx = Math.Clamp((point.X - EyesPanel.ActualWidth / 2) / Math.Max(1, EyesPanel.ActualWidth / 2), -1, 1) * 1.2;
        EyeLeft.Margin = new Thickness(3 + dx, 0, 0, 0);
        EyeRight.Margin = new Thickness(_settings.EyeSpacing + dx, 0, 0, 0);
    }

    private void BlinkEyes()
    {
        _blinkTimer.Stop();
        if (_settings.EyesEnabled)
        {
            var blink = new DoubleAnimation(0.08, TimeSpan.FromMilliseconds(90)) { AutoReverse = true };
            ((ScaleTransform)EyeLeft.RenderTransform).BeginAnimation(ScaleTransform.ScaleYProperty, blink);
            ((ScaleTransform)EyeRight.RenderTransform).BeginAnimation(ScaleTransform.ScaleYProperty, blink);
        }
        _blinkTimer.Interval = TimeSpan.FromSeconds(Math.Max(1.5, _settings.BlinkIntervalSeconds + _random.NextDouble() * 2.5));
        _blinkTimer.Start();
    }

    private void ApplySettingsToUi()
    {
        _loadingSettings = true;
        SelectCombo(ThemeCombo, _settings.Theme);
        SelectCombo(EyeShapeCombo, _settings.EyeShape);
        EyesEnabledCheck.IsChecked = _settings.EyesEnabled;
        EyeTrackingCheck.IsChecked = _settings.EyeTracking;
        EyeSizeSlider.Value = _settings.EyeSize;
        EyeSpacingSlider.Value = _settings.EyeSpacing;
        EyeGlowSlider.Value = _settings.EyeGlow;
        BlinkSlider.Value = _settings.BlinkIntervalSeconds;
        _loadingSettings = false;
        ApplyEyeAppearance();
    }

    private static void SelectCombo(ComboBox combo, string value)
    {
        foreach (ComboBoxItem item in combo.Items)
            if (string.Equals(item.Content?.ToString(), value, StringComparison.OrdinalIgnoreCase))
            { combo.SelectedItem = item; return; }
        if (combo.Items.Count > 0) combo.SelectedIndex = 0;
    }

    private void Settings_Changed(object sender, RoutedEventArgs e) => SaveSettingsFromUi();
    private void Settings_Changed(object sender, SelectionChangedEventArgs e) => SaveSettingsFromUi();
    private void Settings_Changed(object sender, RoutedPropertyChangedEventArgs<double> e) => SaveSettingsFromUi();

    private void SaveSettingsFromUi()
    {
        if (_loadingSettings || ThemeCombo.SelectedItem is null || EyeShapeCombo.SelectedItem is null) return;
        _settings.Theme = ((ComboBoxItem)ThemeCombo.SelectedItem).Content?.ToString() ?? "Pure Black";
        _settings.EyeShape = ((ComboBoxItem)EyeShapeCombo.SelectedItem).Content?.ToString() ?? "Vertical";
        _settings.EyesEnabled = EyesEnabledCheck.IsChecked == true;
        _settings.EyeTracking = EyeTrackingCheck.IsChecked == true;
        _settings.EyeSize = EyeSizeSlider.Value;
        _settings.EyeSpacing = EyeSpacingSlider.Value;
        _settings.EyeGlow = EyeGlowSlider.Value;
        _settings.BlinkIntervalSeconds = BlinkSlider.Value;
        _storageSaveFocusMinutes();
        SaveSettings();
        ApplyEyeAppearance();
    }

    private void _storageSaveFocusMinutes() => _settings.FocusMinutes = 25;

    private void ApplyEyeAppearance()
    {
        EyesPanel.Visibility = _settings.EyesEnabled ? Visibility.Visible : Visibility.Collapsed;
        var theme = _settings.Theme switch
        {
            "Ember Dark" => ("#FF9B65", "#493025", "#170F0C"),
            "Ocean Blue" => ("#63C9FF", "#243D52", "#0A111A"),
            "Silver Light" => ("#C6CBD8", "#3A3D48", "#ECEEF3"),
            _ => ("#A8BFFF", "#292C37", "#07080C")
        };
        var brush = new SolidColorBrush((Color)ColorConverter.ConvertFromString(theme.Item1));
        foreach (var eye in new[] { EyeLeft, EyeRight })
        {
            eye.Background = brush;
            eye.Width = _settings.EyeShape == "Round" ? _settings.EyeSize : Math.Max(4, _settings.EyeSize * (_settings.EyeShape == "Oval" ? 0.72 : 0.43));
            eye.Height = _settings.EyeSize;
            eye.CornerRadius = new CornerRadius(_settings.EyeShape == "Vertical" ? eye.Width / 2 : eye.Height / 2);
            eye.Effect = _settings.EyeGlow <= 0 ? null : new DropShadowEffect
            {
                Color = brush.Color, BlurRadius = _settings.EyeGlow * 1.5,
                ShadowDepth = 0, Opacity = Math.Min(1, _settings.EyeGlow / 24)
            };
        }
        EyeRight.Margin = new Thickness(_settings.EyeSpacing, 0, 0, 0);
        Shell.BorderBrush = new SolidColorBrush((Color)ColorConverter.ConvertFromString(theme.Item2));
        Shell.Background = new SolidColorBrush((Color)ColorConverter.ConvertFromString(theme.Item3));
        _blinkTimer.Interval = TimeSpan.FromSeconds(Math.Max(1.5, _settings.BlinkIntervalSeconds));
    }

    protected override void OnClosed(EventArgs e)
    {
        _clockTimer.Stop(); _blinkTimer.Stop(); _clipboardTimer.Stop();
        _focusTimer.Stop(); _collapseTimer.Stop();
        SaveSettings(); SaveFiles(); SaveClipboard();
        base.OnClosed(e);
    }

    public sealed class AppSettings
    {
        public string Theme { get; set; } = "Pure Black";
        public bool EyesEnabled { get; set; } = true;
        public bool EyeTracking { get; set; } = true;
        public string EyeShape { get; set; } = "Vertical";
        public double EyeSize { get; set; } = 14;
        public double EyeSpacing { get; set; } = 13;
        public double EyeGlow { get; set; } = 12;
        public double BlinkIntervalSeconds { get; set; } = 4.5;
        public bool ClipboardTracking { get; set; }
        public int FocusMinutes { get; set; } = 25;
    }
}