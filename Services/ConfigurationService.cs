using System;
using System.IO;
using System.Threading.Tasks;
using Microsoft.Extensions.Logging;

namespace StoryDownloader.Services
{
    public class ConfigurationService : IConfigurationService
    {
        private readonly ILogger<ConfigurationService> _logger;
        private readonly string _configPath;

        public ConfigurationService(ILogger<ConfigurationService> logger)
        {
            _logger = logger;
            _configPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "config.json");
        }

        public async Task<string> GetDownloadDirectoryAsync()
        {
            try
            {
                var config = await LoadConfigAsync();
                return config.DownloadDirectory ?? "Downloads";
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to get download directory");
                return "Downloads";
            }
        }

        public async Task<int> GetMaxConcurrentDownloadsAsync()
        {
            try
            {
                var config = await LoadConfigAsync();
                return config.MaxConcurrentDownloads ?? 5;
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to get max concurrent downloads");
                return 5;
            }
        }

        public async Task<string[]> GetDefaultSourcesAsync()
        {
            try
            {
                var config = await LoadConfigAsync();
                return config.DefaultSources ?? new[] { "internet_archive", "project_gutenberg" };
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to get default sources");
                return new[] { "internet_archive", "project_gutenberg" };
            }
        }

        public async Task SetDownloadDirectoryAsync(string path)
        {
            try
            {
                var config = await LoadConfigAsync();
                config.DownloadDirectory = path;
                await SaveConfigAsync(config);
                _logger.LogInformation("Updated download directory to: {Path}", path);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to set download directory: {Path}", path);
                throw;
            }
        }

        public async Task SetMaxConcurrentDownloadsAsync(int maxDownloads)
        {
            try
            {
                var config = await LoadConfigAsync();
                config.MaxConcurrentDownloads = maxDownloads;
                await SaveConfigAsync(config);
                _logger.LogInformation("Updated max concurrent downloads to: {Max}", maxDownloads);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to set max concurrent downloads: {Max}", maxDownloads);
                throw;
            }
        }

        public async Task SetDefaultSourcesAsync(string[] sources)
        {
            try
            {
                var config = await LoadConfigAsync();
                config.DefaultSources = sources;
                await SaveConfigAsync(config);
                _logger.LogInformation("Updated default sources to: {Sources}", string.Join(", ", sources));
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to set default sources");
                throw;
            }
        }

        private async Task<AppConfig> LoadConfigAsync()
        {
            if (File.Exists(_configPath))
            {
                var json = await File.ReadAllTextAsync(_configPath);
                return System.Text.Json.JsonSerializer.Deserialize<AppConfig>(json) ?? new AppConfig();
            }
            
            // Return default config if file doesn't exist
            return new AppConfig
            {
                DownloadDirectory = "Downloads",
                MaxConcurrentDownloads = 5,
                DefaultSources = new[] { "internet_archive", "project_gutenberg" }
            };
        }

        private async Task SaveConfigAsync(AppConfig config)
        {
            var json = System.Text.Json.JsonSerializer.Serialize(config, new System.Text.Json.JsonSerializerOptions { WriteIndented = true });
            await File.WriteAllTextAsync(_configPath, json);
        }

        private class AppConfig
        {
            public string? DownloadDirectory { get; set; }
            public int? MaxConcurrentDownloads { get; set; }
            public string[]? DefaultSources { get; set; }
        }
    }
}
