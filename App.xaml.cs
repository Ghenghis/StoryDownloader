using System.Windows;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using StoryDownloader.Services;
using StoryDownloader.ViewModels;

namespace StoryDownloader
{
    public partial class App : Application
    {
        private ServiceProvider? _serviceProvider;

        protected override void OnStartup(StartupEventArgs e)
        {
            base.OnStartup(e);

            // Load environment configuration from .env.local
            EnvironmentConfig.Load();

            // Configure dependency injection
            var services = new ServiceCollection();
            ConfigureServices(services);
            _serviceProvider = services.BuildServiceProvider();

            // Configure logging
            var loggerFactory = _serviceProvider.GetRequiredService<ILoggerFactory>();
            var logger = loggerFactory.CreateLogger<App>();
            logger.LogInformation("Story Extraction System starting up...");
            logger.LogInformation(EnvironmentConfig.GetSummary());

            // Show main window
            var mainWindow = _serviceProvider.GetRequiredService<MainWindow>();
            mainWindow.Show();
        }

        private void ConfigureServices(IServiceCollection services)
        {
            // Logging
            services.AddLogging(builder =>
            {
                builder.AddConsole();
                builder.SetMinimumLevel(LogLevel.Information);
            });

            // Services
            services.AddSingleton<IDownloadService, PythonBackendService>();
            services.AddSingleton<IFileSystemService, FileSystemService>();
            services.AddSingleton<IConfigurationService, ConfigurationService>();

            // ViewModels
            services.AddTransient<MainViewModel>();

            // Views
            services.AddTransient<MainWindow>();
        }

        protected override void OnExit(ExitEventArgs e)
        {
            var logger = _serviceProvider?.GetRequiredService<ILogger<App>>();
            logger?.LogInformation("Story Extraction System shutting down...");
            _serviceProvider?.Dispose();
            base.OnExit(e);
        }
    }
}
