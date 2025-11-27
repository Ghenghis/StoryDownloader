using System.Collections.Generic;
using System.Threading.Tasks;
using StoryDownloader.Models;

namespace StoryDownloader.Services
{
    public interface IDownloadService
    {
        event System.EventHandler<DownloadProgressEventArgs>? DownloadProgressChanged;
        event System.EventHandler<DownloadStatusEventArgs>? DownloadStatusChanged;
        event System.EventHandler<SearchCompletedEventArgs>? SearchCompleted;

        Task<List<StoryItem>> SearchStoriesAsync(string query, string topic, List<string> sources);
        Task DownloadStoryAsync(StoryItem story, string topic);
        Task<List<StoryItem>> GetDownloadHistoryAsync();
    }

    public class DownloadProgressEventArgs : System.EventArgs
    {
        public double ProgressPercentage { get; set; }
        public double SpeedKBPerSecond { get; set; }
        public string CurrentFile { get; set; } = string.Empty;
        public long BytesDownloaded { get; set; }
        public long TotalBytes { get; set; }
    }

    public class DownloadStatusEventArgs : System.EventArgs
    {
        public string Status { get; set; } = string.Empty;
        public string CurrentFile { get; set; } = string.Empty;
        public bool IsCompleted { get; set; }
    }

    public class SearchCompletedEventArgs : System.EventArgs
    {
        public int ResultCount { get; set; }
        public string[] Sources { get; set; } = System.Array.Empty<string>();
        public string Query { get; set; } = string.Empty;
        public string Topic { get; set; } = string.Empty;
    }
}
