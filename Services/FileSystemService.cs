using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.Extensions.Logging;
using StoryDownloader.Models;

namespace StoryDownloader.Services
{
    public class FileSystemService : IFileSystemService
    {
        private readonly ILogger<FileSystemService> _logger;
        private readonly string _downloadsPath;

        public FileSystemService(ILogger<FileSystemService> logger)
        {
            _logger = logger;
            _downloadsPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Downloads");
            Directory.CreateDirectory(_downloadsPath);
        }

        public async Task<DownloadStatistics> GetStatisticsAsync()
        {
            try
            {
                var stats = new DownloadStatistics
                {
                    DownloadDirectory = _downloadsPath,
                    MaxConcurrentDownloads = 5,
                    DefaultSources = new[] { "internet_archive", "project_gutenberg" }
                };

                if (Directory.Exists(_downloadsPath))
                {
                    var allFiles = Directory.GetFiles(_downloadsPath, "*.*", SearchOption.AllDirectories);
                    
                    stats.TotalFiles = allFiles.Length;
                    stats.TotalSizeBytes = allFiles.Sum(f => new FileInfo(f).Length);

                    // Get topics (directories in downloads root)
                    var topicDirs = Directory.GetDirectories(_downloadsPath);
                    stats.TopicsDiscovered = topicDirs.Length;
                    stats.TopicList.AddRange(topicDirs.Select(Path.GetFileName).Where(n => n != null).Cast<string>());

                    // Get file types (subdirectories within topics)
                    var fileTypes = new HashSet<string>();
                    foreach (var topicDir in topicDirs)
                    {
                        var formatDirs = Directory.GetDirectories(topicDir);
                        foreach (var formatDir in formatDirs)
                        {
                            var name = Path.GetFileName(formatDir);
                            if (!string.IsNullOrEmpty(name))
                            {
                                fileTypes.Add(name);
                            }
                        }
                    }

                    stats.FileTypesFound = fileTypes.Count;
                    stats.FileTypeList.AddRange(fileTypes);
                }

                return await Task.FromResult(stats);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to get statistics");
                return new DownloadStatistics();
            }
        }

        public async Task<List<OrganizationNode>> GetOrganizationTreeAsync()
        {
            try
            {
                var tree = new List<OrganizationNode>();

                if (!Directory.Exists(_downloadsPath))
                {
                    tree.Add(new OrganizationNode("No downloads yet", "[EMPTY]", ""));
                    return await Task.FromResult(tree);
                }

                // Scan topics
                foreach (var topicDir in Directory.GetDirectories(_downloadsPath))
                {
                    var topicName = Path.GetFileName(topicDir);
                    var topicNode = new OrganizationNode(topicName, "[TOPIC]", "");
                    topicNode.FullPath = topicDir;
                    topicNode.IsDirectory = true;

                    // Scan formats within topic
                    var formatDirs = Directory.GetDirectories(topicDir);
                    foreach (var formatDir in formatDirs)
                    {
                        var formatName = Path.GetFileName(formatDir);
                        var formatNode = new OrganizationNode(formatName, "[TYPE]", "");
                        formatNode.FullPath = formatDir;
                        formatNode.IsDirectory = true;

                        // Scan files within format
                        var files = Directory.GetFiles(formatDir);
                        foreach (var filePath in files)
                        {
                            var fileInfo = new FileInfo(filePath);
                            var fileNode = new OrganizationNode(
                                fileInfo.Name, 
                                "[FILE]", 
                                $"({FormatFileSize(fileInfo.Length)})"
                            );
                            fileNode.FullPath = filePath;
                            fileNode.IsDirectory = false;
                            fileNode.SizeBytes = fileInfo.Length;
                            fileNode.FileCount = 1;

                            formatNode.Children.Add(fileNode);
                            formatNode.FileCount++;
                            formatNode.SizeBytes += fileInfo.Length;
                        }

                        topicNode.Children.Add(formatNode);
                        topicNode.FileCount += formatNode.FileCount;
                        topicNode.SizeBytes += formatNode.SizeBytes;
                    }

                    // Update topic info
                    topicNode.Info = $"({topicNode.FileCount} files, {FormatFileSize(topicNode.SizeBytes)})";
                    tree.Add(topicNode);
                }

                return await Task.FromResult(tree);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to get organization tree");
                return new List<OrganizationNode>
                {
                    new OrganizationNode("Error loading tree", "[ERROR]", ex.Message)
                };
            }
        }

        public async Task<string> GetDownloadDirectoryAsync()
        {
            return await Task.FromResult(_downloadsPath);
        }

        public async Task<bool> CreateDirectoryStructureAsync(string topic, string format)
        {
            try
            {
                var topicDir = Path.Combine(_downloadsPath, topic);
                var formatDir = Path.Combine(topicDir, format);

                Directory.CreateDirectory(topicDir);
                Directory.CreateDirectory(formatDir);

                _logger.LogInformation("Created directory structure: {Path}", formatDir);
                return await Task.FromResult(true);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to create directory structure for topic {Topic}, format {Format}", topic, format);
                return await Task.FromResult(false);
            }
        }

        public async Task<bool> DeleteFileAsync(string filePath)
        {
            try
            {
                if (File.Exists(filePath))
                {
                    File.Delete(filePath);
                    _logger.LogInformation("Deleted file: {Path}", filePath);
                    return await Task.FromResult(true);
                }
                return await Task.FromResult(false);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to delete file: {Path}", filePath);
                return await Task.FromResult(false);
            }
        }

        public async Task<bool> MoveFileAsync(string sourcePath, string destinationPath)
        {
            try
            {
                if (File.Exists(sourcePath))
                {
                    // Ensure destination directory exists
                    var destDir = Path.GetDirectoryName(destinationPath);
                    if (!string.IsNullOrEmpty(destDir))
                    {
                        Directory.CreateDirectory(destDir);
                    }

                    File.Move(sourcePath, destinationPath);
                    _logger.LogInformation("Moved file from {Source} to {Destination}", sourcePath, destinationPath);
                    return await Task.FromResult(true);
                }
                return await Task.FromResult(false);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to move file from {Source} to {Destination}", sourcePath, destinationPath);
                return await Task.FromResult(false);
            }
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
