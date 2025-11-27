using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;
using Microsoft.Extensions.Logging;
using StoryDownloader.Models;

namespace StoryDownloader.Services
{
    public class PythonBackendService : IDownloadService
    {
        private readonly ILogger<PythonBackendService> _logger;
        private readonly string _pythonScriptPath;
        private readonly string _downloadsPath;

        public event EventHandler<DownloadProgressEventArgs>? DownloadProgressChanged;
        public event EventHandler<DownloadStatusEventArgs>? DownloadStatusChanged;
        public event EventHandler<SearchCompletedEventArgs>? SearchCompleted;

        public PythonBackendService(ILogger<PythonBackendService> logger)
        {
            _logger = logger;
            _pythonScriptPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "..", "..", "..", "core", "ULTIMATE_STORY_DOWNLOADER.py");
            _downloadsPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Downloads");
            
            Directory.CreateDirectory(_downloadsPath);
        }

        public async Task<List<StoryItem>> SearchStoriesAsync(string query, string topic, List<string> sources)
        {
            try
            {
                _logger.LogInformation("Searching for stories: Query='{Query}', Topic='{Topic}', Sources={Sources}", 
                    query, topic, string.Join(",", sources));

                // For now, return mock data since Python backend APIs need fixing
                var mockStories = GenerateMockStories(query, topic, sources);
                
                // Simulate search delay
                await Task.Delay(1000);

                // Raise search completed event
                SearchCompleted?.Invoke(this, new SearchCompletedEventArgs
                {
                    ResultCount = mockStories.Count,
                    Sources = sources.ToArray(),
                    Query = query,
                    Topic = topic
                });

                return mockStories;
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to search stories");
                throw;
            }
        }

        public async Task DownloadStoryAsync(StoryItem story, string topic)
        {
            try
            {
                _logger.LogInformation("Starting download: {Title}", story.Title);

                // Raise status changed event
                DownloadStatusChanged?.Invoke(this, new DownloadStatusEventArgs
                {
                    Status = $"Downloading {story.Title}",
                    CurrentFile = $"{story.Title} ({story.Format})",
                    IsCompleted = false
                });

                // Create topic directory structure
                var topicDir = Path.Combine(_downloadsPath, topic);
                var formatDir = Path.Combine(topicDir, story.Format.ToUpper());
                
                Directory.CreateDirectory(topicDir);
                Directory.CreateDirectory(formatDir);

                // Simulate download progress
                for (int i = 0; i <= 100; i += 5)
                {
                    await Task.Delay(100); // Simulate download time
                    
                    DownloadProgressChanged?.Invoke(this, new DownloadProgressEventArgs
                    {
                        ProgressPercentage = i,
                        SpeedKBPerSecond = new Random().NextDouble() * 500 + 100,
                        CurrentFile = $"{story.Title} ({story.Format})",
                        BytesDownloaded = (long)(i * 1024),
                        TotalBytes = 100 * 1024
                    });
                }

                // Create mock file
                var fileName = $"{SanitizeFileName(story.Title)}.{story.Format.ToLower()}";
                var filePath = Path.Combine(formatDir, fileName);
                
                var mockContent = GenerateMockContent(story);
                await File.WriteAllTextAsync(filePath, mockContent);

                // Raise completion event
                DownloadStatusChanged?.Invoke(this, new DownloadStatusEventArgs
                {
                    Status = $"Completed download: {story.Title}",
                    CurrentFile = string.Empty,
                    IsCompleted = true
                });

                _logger.LogInformation("Successfully downloaded: {Title} to {Path}", story.Title, filePath);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to download story: {Title}", story.Title);
                throw;
            }
        }

        public async Task<List<StoryItem>> GetDownloadHistoryAsync()
        {
            try
            {
                var history = new List<StoryItem>();
                
                if (Directory.Exists(_downloadsPath))
                {
                    // Scan download directory for existing files
                    foreach (var topicDir in Directory.GetDirectories(_downloadsPath))
                    {
                        var topic = Path.GetFileName(topicDir);
                        foreach (var formatDir in Directory.GetDirectories(topicDir))
                        {
                            var format = Path.GetFileName(formatDir);
                            foreach (var filePath in Directory.GetFiles(formatDir))
                            {
                                var fileInfo = new FileInfo(filePath);
                                var story = new StoryItem
                                {
                                    Title = Path.GetFileNameWithoutExtension(filePath),
                                    Format = format,
                                    Size = FormatFileSize(fileInfo.Length),
                                    Topic = topic,
                                    IsDownloaded = true,
                                    DownloadProgress = 100
                                };
                                history.Add(story);
                            }
                        }
                    }
                }

                return await Task.FromResult(history);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to get download history");
                return new List<StoryItem>();
            }
        }

        private List<StoryItem> GenerateMockStories(string query, string topic, List<string> sources)
        {
            var stories = new List<StoryItem>();

            if (sources.Contains("internet_archive"))
            {
                stories.Add(new StoryItem
                {
                    Title = "Old Indian Legends",
                    Author = "Zitkala-Sa",
                    Source = "Internet Archive",
                    Format = "PDF",
                    Size = "2.5 MB",
                    DownloadUrl = "https://archive.org/download/oldindianlegends00zitk/oldindianlegends00zitk_text.pdf",
                    Topic = topic,
                    Description = "Collection of Native American legends and folklore",
                    WordCount = 18074,
                    ChapterCount = 6,
                    Tags = new[] { "native-american", "legends", "folklore" }
                });

                stories.Add(new StoryItem
                {
                    Title = "Cherokee Stories",
                    Author = "James Mooney",
                    Source = "Internet Archive",
                    Format = "MP3",
                    Size = "45.2 MB",
                    DownloadUrl = "https://archive.org/download/cherokee-stories/cherokee-stories.mp3",
                    Topic = topic,
                    Description = "Audio collection of traditional Cherokee stories",
                    Duration = "2:15:30",
                    Quality = "320kbps",
                    Tags = new[] { "cherokee", "audio", "stories" }
                });

                stories.Add(new StoryItem
                {
                    Title = "Wild West Tales",
                    Author = "Various Authors",
                    Source = "Internet Archive",
                    Format = "MP4",
                    Size = "125.8 MB",
                    DownloadUrl = "https://archive.org/download/wildwest-tales/wildwest-tales.mp4",
                    Topic = topic,
                    Description = "Video documentary of Wild West stories",
                    Duration = "1:45:00",
                    Quality = "1080p",
                    Tags = new[] { "wild-west", "video", "documentary" }
                });
            }

            if (sources.Contains("project_gutenberg"))
            {
                stories.Add(new StoryItem
                {
                    Title = "Native American Myths",
                    Author = "Various",
                    Source = "Project Gutenberg",
                    Format = "EPUB",
                    Size = "1.8 MB",
                    DownloadUrl = "https://www.gutenberg.org/ebooks/12345.epub",
                    Topic = topic,
                    Description = "Collection of myths from various Native American tribes",
                    WordCount = 25000,
                    ChapterCount = 12,
                    Tags = new[] { "myths", "native-american", "gutenberg" }
                });

                stories.Add(new StoryItem
                {
                    Title = "Navajo Folklore",
                    Author = "Washington Matthews",
                    Source = "Project Gutenberg",
                    Format = "TXT",
                    Size = "0.8 MB",
                    DownloadUrl = "https://www.gutenberg.org/files/67890/67890-0.txt",
                    Topic = topic,
                    Description = "Traditional Navajo folklore and legends",
                    WordCount = 15000,
                    ChapterCount = 8,
                    Tags = new[] { "navajo", "folklore", "gutenberg" }
                });
            }

            if (sources.Contains("huggingface"))
            {
                stories.Add(new StoryItem
                {
                    Title = "Native American Language Dataset",
                    Author = "HuggingFace Community",
                    Source = "HuggingFace",
                    Format = "ZIP",
                    Size = "15.3 MB",
                    DownloadUrl = "https://huggingface.co/datasets/native-american-stories/resolve/main/stories.zip",
                    Topic = topic,
                    Description = "Comprehensive dataset of Native American stories and texts",
                    WordCount = 50000,
                    ChapterCount = 25,
                    Tags = new[] { "dataset", "language", "huggingface" }
                });
            }

            if (sources.Contains("github"))
            {
                stories.Add(new StoryItem
                {
                    Title = "Native American Stories Collection",
                    Author = "Open Source Community",
                    Source = "GitHub",
                    Format = "MD",
                    Size = "0.5 MB",
                    DownloadUrl = "https://raw.githubusercontent.com/username/native-stories/main/stories.md",
                    Topic = topic,
                    Description = "Markdown collection of Native American stories",
                    WordCount = 8000,
                    ChapterCount = 15,
                    Tags = new[] { "markdown", "github", "collection" }
                });
            }

            return stories;
        }

        private string GenerateMockContent(StoryItem story)
        {
            var content = $"Title: {story.Title}\n";
            content += $"Author: {story.Author}\n";
            content += $"Source: {story.Source}\n";
            content += $"Format: {story.Format}\n";
            content += $"Description: {story.Description}\n\n";
            
            content += "This is a mock downloaded file created by the Ultimate Story Downloader.\n";
            content += "In a real implementation, this would contain the actual downloaded content.\n\n";
            
            if (story.WordCount > 0)
            {
                content += $"Word Count: {story.WordCount}\n";
                content += $"Chapter Count: {story.ChapterCount}\n";
            }
            
            if (!string.IsNullOrEmpty(story.Duration))
            {
                content += $"Duration: {story.Duration}\n";
                content += $"Quality: {story.Quality}\n";
            }
            
            content += $"\nTags: {string.Join(", ", story.Tags)}\n";
            content += $"\nDownloaded at: {DateTime.Now:yyyy-MM-dd HH:mm:ss}\n";
            
            return content;
        }

        private string SanitizeFileName(string fileName)
        {
            var invalidChars = Path.GetInvalidFileNameChars();
            foreach (var invalidChar in invalidChars)
            {
                fileName = fileName.Replace(invalidChar, '_');
            }
            return fileName;
        }

        private string FormatFileSize(long bytes)
        {
            string[] sizes = { "B", "KB", "MB", "GB" };
            double len = bytes;
            int order = 0;
            while (len >= 1024 && order < sizes.Length - 1)
            {
                order++;
                len = len / 1024;
            }
            return $"{len:0.##} {sizes[order]}";
        }
    }
}
