using System.Threading.Tasks;

namespace StoryDownloader.Services
{
    public interface IConfigurationService
    {
        Task<string> GetDownloadDirectoryAsync();
        Task<int> GetMaxConcurrentDownloadsAsync();
        Task<string[]> GetDefaultSourcesAsync();
        Task SetDownloadDirectoryAsync(string path);
        Task SetMaxConcurrentDownloadsAsync(int maxDownloads);
        Task SetDefaultSourcesAsync(string[] sources);
    }
}
