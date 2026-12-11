using System.Windows;

namespace LxH.Notch;

public partial class App : Application
{
    protected override void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);
        ShutdownMode = ShutdownMode.OnLastWindowClose;
        var window = new MainWindow();
        MainWindow = window;
        window.Show();
    }
}