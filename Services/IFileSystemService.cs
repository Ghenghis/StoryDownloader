using System.Collections.Generic;
using System.Threading.Tasks;
using StoryDownloader.Models;

namespace StoryDownloader.Services
{
    public interface IFileSystemService
    {
        Task<DownloadStatistics> GetStatisticsAsync();
        Task<List<OrganizationNode>> GetOrganizationTreeAsync();
        Task<string> GetDownloadDirectoryAsync();
        Task<bool> CreateDirectoryStructureAsync(string topic, string format);
        Task<bool> DeleteFileAsync(string filePath);
        Task<bool> MoveFileAsync(string sourcePath, string destinationPath);
    }

    public class DownloadStatistics
    {
        public int TotalFiles { get; set; }
        public long TotalSizeBytes { get; set; }
        public int TopicsDiscovered { get; set; }
        public int FileTypesFound { get; set; }
        public string DownloadDirectory { get; set; } = string.Empty;
        public List<string> TopicList { get; set; } = new();
        public List<string> FileTypeList { get; set; } = new();
        public int MaxConcurrentDownloads { get; set; } = 5;
        public string[] DefaultSources { get; set; } = { "internet_archive", "project_gutenberg" };
    }
}
