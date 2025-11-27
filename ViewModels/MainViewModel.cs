using System;
using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Input;
using System.Windows.Threading;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using Microsoft.Extensions.Logging;
using StoryDownloader.Models;
using StoryDownloader.Services;

namespace StoryDownloader.ViewModels
{
    public partial class MainViewModel : ObservableObject
    {
        private readonly ILogger<MainViewModel> _logger;
        private readonly IDownloadService _downloadService;
        private readonly IFileSystemService _fileSystemService;
        private readonly DispatcherTimer _statusTimer;
        private readonly DispatcherTimer _progressTimer;
        private bool _isRunning = false;

        [ObservableProperty]
        private int _selectedTabIndex = 0;

        [ObservableProperty]
        private string _searchQuery = "Native American Stories";

        [ObservableProperty]
        private string _topic = "Native-Americans";

        [ObservableProperty]
        private string _outputDirectory = @"G:\StoryDownloads";

        // Primary Sources
        [ObservableProperty]
        private bool _useInternetArchive = true;

        [ObservableProperty]
        private bool _useProjectGutenberg = true;

        [ObservableProperty]
        private bool _useOpenLibrary = true;

        [ObservableProperty]
        private bool _useLibriVox = true;

        [ObservableProperty]
        private bool _useStandardEbooks = true;

        [ObservableProperty]
        private bool _useLOC = false;

        [ObservableProperty]
        private bool _useFadedPage = true;

        [ObservableProperty]
        private bool _useManyBooks = true;

        // AI/ML Sources
        [ObservableProperty]
        private bool _useHuggingFace = true;

        [ObservableProperty]
        private bool _useKaggle = false;

        [ObservableProperty]
        private bool _useCommonCrawl = false;

        [ObservableProperty]
        private bool _useGitHub = true;

        [ObservableProperty]
        private bool _useGitLab = false;

        [ObservableProperty]
        private bool _useArXiv = false;

        [ObservableProperty]
        private bool _useSemanticScholar = false;

        [ObservableProperty]
        private bool _useDataGov = false;

        // Automation Options
        [ObservableProperty]
        private bool _enableAgents = true;

        [ObservableProperty]
        private bool _autoExtractAll = false;

        [ObservableProperty]
        private bool _bruteForceMode = false;

        [ObservableProperty]
        private bool _deepScrape = false;

        [ObservableProperty]
        private bool _autoOrganize = true;

        [ObservableProperty]
        private bool _deduplicate = true;

        [ObservableProperty]
        private bool _parallelDownloads = true;

        [ObservableProperty]
        private bool _resumeFailed = true;

        // ============================================================
        // AI PROVIDER CONFIGURATION
        // ============================================================

        // Cloud AI Providers
        [ObservableProperty]
        private bool _useOpenAI = false;

        [ObservableProperty]
        private string _openAIApiKey = string.Empty;

        [ObservableProperty]
        private bool _useAnthropic = false;

        [ObservableProperty]
        private string _anthropicApiKey = string.Empty;

        [ObservableProperty]
        private bool _useGoogleGemini = false;

        [ObservableProperty]
        private string _geminiApiKey = string.Empty;

        // Local AI Providers
        [ObservableProperty]
        private bool _useLMStudio = true;

        [ObservableProperty]
        private string _lmStudioUrl = "http://192.168.0.3:1234";

        [ObservableProperty]
        private string _lmStudioModel = "qwen2.5-14b-instruct";

        [ObservableProperty]
        private bool _useOllama = true;

        [ObservableProperty]
        private string _ollamaUrl = "http://localhost:11434";

        [ObservableProperty]
        private string _ollamaModel = "llama3.1:70b";

        // GPU Configuration
        [ObservableProperty]
        private bool _useGPU0 = true;

        [ObservableProperty]
        private bool _useGPU1 = true;

        [ObservableProperty]
        private double _gpu0Usage = 0;

        [ObservableProperty]
        private double _gpu1Usage = 0;

        [ObservableProperty]
        private bool _gpuModeSeparate = true;

        [ObservableProperty]
        private bool _gpuModeCombined = false;

        // Scraping Configuration
        [ObservableProperty]
        private bool _useProxy = false;

        [ObservableProperty]
        private bool _rotateUserAgent = true;

        [ObservableProperty]
        private bool _respectRobotsTxt = true;

        [ObservableProperty]
        private int _requestDelayMs = 1000;

        [ObservableProperty]
        private int _newSourceThreshold = 50;

        [ObservableProperty]
        private bool _autoRecompileDatabase = true;

        [ObservableProperty]
        private string _activeAIProvider = "LM Studio";

        // Status Properties
        [ObservableProperty]
        private string _searchStatus = "Ready";

        [ObservableProperty]
        private string _resultsSummary = "No results yet";

        [ObservableProperty]
        private ObservableCollection<StoryItem> _searchResults = new();

        [ObservableProperty]
        private StoryItem? _selectedStory;

        [ObservableProperty]
        private double _overallDownloadProgress = 0;

        [ObservableProperty]
        private string _overallDownloadStatus = "No downloads in progress";

        [ObservableProperty]
        private string _currentStatus = "Ready";

        [ObservableProperty]
        private string _downloadSpeed = "0 KB/s";

        [ObservableProperty]
        private string _currentDownloadInfo = "No active downloads";

        [ObservableProperty]
        private string _currentTime = DateTime.Now.ToString("HH:mm:ss");

        [ObservableProperty]
        private string _activeSourceCount = "16";

        [ObservableProperty]
        private string _storageUsed = "0 GB / 1.5 TB";

        [ObservableProperty]
        private int _totalDownloads = 0;

        [ObservableProperty]
        private double _totalSizeMB = 0;

        [ObservableProperty]
        private int _topicsDiscovered = 0;

        [ObservableProperty]
        private int _fileTypesFound = 0;

        [ObservableProperty]
        private int _totalDownloadedFiles = 0;

        [ObservableProperty]
        private double _totalDownloadedSize = 0;

        [ObservableProperty]
        private string _detailedStatistics = "Loading statistics...";

        [ObservableProperty]
        private ObservableCollection<OrganizationNode> _organizationTree = new();

        public MainViewModel(
            ILogger<MainViewModel> logger,
            IDownloadService downloadService,
            IFileSystemService fileSystemService)
        {
            _logger = logger;
            _downloadService = downloadService;
            _fileSystemService = fileSystemService;

            // Load AI configuration from .env.local
            LoadAIConfiguration();

            // Subscribe to download service events
            _downloadService.DownloadProgressChanged += OnDownloadProgressChanged;
            _downloadService.DownloadStatusChanged += OnDownloadStatusChanged;
            _downloadService.SearchCompleted += OnSearchCompleted;

            // Initialize status timer
            _statusTimer = new DispatcherTimer
            {
                Interval = TimeSpan.FromSeconds(1)
            };
            _statusTimer.Tick += (s, e) => CurrentTime = DateTime.Now.ToString("HH:mm:ss");
            _statusTimer.Start();

            // Initialize progress timer
            _progressTimer = new DispatcherTimer
            {
                Interval = TimeSpan.FromMilliseconds(500)
            };
            _progressTimer.Tick += UpdateProgressInfo;
            _progressTimer.Start();

            // Load initial data
            _ = Task.Run(LoadInitialData);
        }

        private void LoadAIConfiguration()
        {
            // Load from EnvironmentConfig (reads .env.local)
            if (EnvironmentConfig.HasValidOpenAIKey())
            {
                OpenAIApiKey = EnvironmentConfig.OpenAIApiKey;
                UseOpenAI = true;
            }
            if (EnvironmentConfig.HasValidAnthropicKey())
            {
                AnthropicApiKey = EnvironmentConfig.AnthropicApiKey;
                UseAnthropic = true;
            }
            if (EnvironmentConfig.HasValidGeminiKey())
            {
                GeminiApiKey = EnvironmentConfig.GoogleGeminiApiKey;
                UseGoogleGemini = true;
            }

            // Local AI providers
            LmStudioUrl = EnvironmentConfig.LMStudioUrl;
            LmStudioModel = EnvironmentConfig.LMStudioDefaultModel;
            OllamaUrl = EnvironmentConfig.OllamaUrl;

            // Determine active AI provider
            var primary = EnvironmentConfig.PrimaryLLMProvider.ToLower();
            ActiveAIProvider = primary switch
            {
                "lmstudio" => "LM Studio",
                "openai" => "OpenAI",
                "anthropic" => "Claude",
                "ollama" => "Ollama",
                _ => "LM Studio"
            };

            _logger.LogInformation($"AI Configuration loaded. Active provider: {ActiveAIProvider}");
        }

        private async Task LoadInitialData()
        {
            try
            {
                await UpdateStatistics();
                await UpdateOrganizationTree();
                UpdateActiveSourceCount();
                _logger.LogInformation("Initial data loaded successfully");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to load initial data");
                CurrentStatus = $"Error loading data: {ex.Message}";
            }
        }

        private void UpdateActiveSourceCount()
        {
            int count = 0;
            if (UseInternetArchive) count++;
            if (UseProjectGutenberg) count++;
            if (UseOpenLibrary) count++;
            if (UseLibriVox) count++;
            if (UseStandardEbooks) count++;
            if (UseLOC) count++;
            if (UseFadedPage) count++;
            if (UseManyBooks) count++;
            if (UseHuggingFace) count++;
            if (UseKaggle) count++;
            if (UseCommonCrawl) count++;
            if (UseGitHub) count++;
            if (UseGitLab) count++;
            if (UseArXiv) count++;
            if (UseSemanticScholar) count++;
            if (UseDataGov) count++;
            ActiveSourceCount = count.ToString();
        }

        [RelayCommand]
        private async Task SearchAsync()
        {
            if (string.IsNullOrWhiteSpace(SearchQuery) || string.IsNullOrWhiteSpace(Topic))
            {
                SearchStatus = "ERROR: Enter both search query and topic";
                return;
            }

            try
            {
                _isRunning = true;
                CurrentStatus = "Searching for content...";
                SearchStatus = "SEARCHING...";
                SearchResults.Clear();

                var sources = GetSelectedSources();
                var results = await _downloadService.SearchStoriesAsync(SearchQuery, Topic, sources);
                
                foreach (var result in results)
                {
                    SearchResults.Add(result);
                }

                SearchStatus = $"COMPLETE: Found {results.Count} items";
                ResultsSummary = $"Found {results.Count} items from {sources.Count} sources";
                CurrentStatus = $"Search complete: {results.Count} items found";
                
                _logger.LogInformation("Search completed: {Count} results", results.Count);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Search failed");
                SearchStatus = $"ERROR: {ex.Message}";
                CurrentStatus = "Search failed";
            }
            finally
            {
                _isRunning = false;
            }
        }

        [RelayCommand]
        private async Task ExtractAllAsync()
        {
            if (!SearchResults.Any())
            {
                CurrentStatus = "ERROR: No items available to extract";
                return;
            }

            _isRunning = true;
            await DownloadStoriesAsync(SearchResults.ToList());
            _isRunning = false;
        }

        [RelayCommand]
        private async Task BruteForceAsync()
        {
            _isRunning = true;
            CurrentStatus = "BRUTE FORCE MODE: Extracting from all sources...";
            SearchStatus = "BRUTE FORCE ACTIVE";
            
            try
            {
                // Search all sources
                var allSources = GetAllSources();
                var results = await _downloadService.SearchStoriesAsync(SearchQuery, Topic, allSources);
                
                SearchResults.Clear();
                foreach (var result in results)
                {
                    SearchResults.Add(result);
                }

                // Download all
                await DownloadStoriesAsync(SearchResults.ToList());
                
                CurrentStatus = "BRUTE FORCE COMPLETE";
                SearchStatus = "BRUTE FORCE COMPLETE";
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Brute force extraction failed");
                CurrentStatus = $"ERROR: {ex.Message}";
            }
            finally
            {
                _isRunning = false;
            }
        }

        [RelayCommand]
        private void Stop()
        {
            _isRunning = false;
            CurrentStatus = "STOPPED by user";
            SearchStatus = "STOPPED";
        }

        [RelayCommand]
        private void SelectAll()
        {
            foreach (var story in SearchResults)
            {
                story.IsSelected = true;
            }
            CurrentStatus = "All items selected";
        }

        [RelayCommand]
        private async Task DownloadSelectedAsync()
        {
            var selectedStories = SearchResults.Where(s => s.IsSelected).ToList();
            if (!selectedStories.Any())
            {
                CurrentStatus = "ERROR: No items selected for download";
                return;
            }

            await DownloadStoriesAsync(selectedStories);
        }

        [RelayCommand]
        private async Task DownloadAllAsync()
        {
            if (!SearchResults.Any())
            {
                CurrentStatus = "ERROR: No items available to download";
                return;
            }

            await DownloadStoriesAsync(SearchResults.ToList());
        }

        [RelayCommand]
        private async Task DownloadSingleAsync(StoryItem story)
        {
            if (story == null) return;

            CurrentStatus = $"Downloading: {story.Title}";
            story.IsDownloading = true;
            story.DownloadProgress = 0;

            try
            {
                await _downloadService.DownloadStoryAsync(story, Topic);
                story.IsDownloaded = true;
                story.IsDownloading = false;
                story.DownloadProgress = 100;
                
                CurrentStatus = $"Downloaded: {story.Title}";
                _logger.LogInformation("Successfully downloaded: {Title}", story.Title);
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to download story: {Title}", story.Title);
                story.IsDownloading = false;
                CurrentStatus = $"ERROR downloading: {story.Title}";
            }

            await UpdateStatistics();
            await UpdateOrganizationTree();
        }

        private System.Collections.Generic.List<string> GetSelectedSources()
        {
            var sources = new System.Collections.Generic.List<string>();
            if (UseInternetArchive) sources.Add("internet_archive");
            if (UseProjectGutenberg) sources.Add("project_gutenberg");
            if (UseOpenLibrary) sources.Add("open_library");
            if (UseLibriVox) sources.Add("librivox");
            if (UseStandardEbooks) sources.Add("standard_ebooks");
            if (UseLOC) sources.Add("loc");
            if (UseFadedPage) sources.Add("faded_page");
            if (UseManyBooks) sources.Add("manybooks");
            if (UseHuggingFace) sources.Add("huggingface");
            if (UseKaggle) sources.Add("kaggle");
            if (UseCommonCrawl) sources.Add("common_crawl");
            if (UseGitHub) sources.Add("github");
            if (UseGitLab) sources.Add("gitlab");
            if (UseArXiv) sources.Add("arxiv");
            if (UseSemanticScholar) sources.Add("semantic_scholar");
            if (UseDataGov) sources.Add("data_gov");
            return sources;
        }

        private System.Collections.Generic.List<string> GetAllSources()
        {
            return new System.Collections.Generic.List<string>
            {
                "internet_archive", "project_gutenberg", "open_library", "librivox",
                "standard_ebooks", "loc", "faded_page", "manybooks", "huggingface",
                "kaggle", "common_crawl", "github", "gitlab", "arxiv", "semantic_scholar", "data_gov"
            };
        }

        private async Task DownloadStoriesAsync(System.Collections.Generic.List<StoryItem> stories)
        {
            CurrentStatus = $"Starting download of {stories.Count} items...";
            OverallDownloadProgress = 0;
            OverallDownloadStatus = $"Downloading {stories.Count} items...";

            var completedCount = 0;
            var totalCount = stories.Count;

            foreach (var story in stories)
            {
                if (!_isRunning) break;

                story.IsDownloading = true;
                story.DownloadProgress = 0;

                try
                {
                    CurrentDownloadInfo = $"{story.Title} ({story.Format})";
                    await _downloadService.DownloadStoryAsync(story, Topic);
                    
                    story.IsDownloaded = true;
                    story.IsDownloading = false;
                    story.DownloadProgress = 100;
                    completedCount++;

                    OverallDownloadProgress = (double)completedCount / totalCount * 100;
                    OverallDownloadStatus = $"Downloaded {completedCount}/{totalCount} items";
                    
                    _logger.LogInformation("Downloaded {Completed}/{Total}: {Title}", completedCount, totalCount, story.Title);
                }
                catch (Exception ex)
                {
                    _logger.LogError(ex, "Failed to download: {Title}", story.Title);
                    story.IsDownloading = false;
                }

                await Task.Delay(100);
            }

            CurrentStatus = $"Download complete: {completedCount}/{totalCount} items";
            OverallDownloadStatus = $"Complete: {completedCount}/{totalCount} items";
            CurrentDownloadInfo = "No active downloads";

            await UpdateStatistics();
            await UpdateOrganizationTree();
        }

        private async Task UpdateStatistics()
        {
            try
            {
                var stats = await _fileSystemService.GetStatisticsAsync();
                
                TotalDownloads = stats.TotalFiles;
                TotalSizeMB = Math.Round(stats.TotalSizeBytes / (1024.0 * 1024.0), 2);
                TopicsDiscovered = stats.TopicsDiscovered;
                FileTypesFound = stats.FileTypesFound;
                TotalDownloadedFiles = stats.TotalFiles;
                TotalDownloadedSize = TotalSizeMB;

                // Update storage display
                var usedGB = TotalSizeMB / 1024.0;
                StorageUsed = $"{usedGB:F2} GB / 1.5 TB";

                DetailedStatistics = $@"
STORY EXTRACTION SYSTEM - STATISTICS
=====================================

Total Downloads: {stats.TotalFiles} files
Total Size: {TotalSizeMB:F2} MB
Topics Discovered: {stats.TopicsDiscovered}
File Types Found: {stats.FileTypesFound}

Download Directory: {stats.DownloadDirectory}

Topics:
{string.Join("\n", stats.TopicList.Select(t => $"   - {t}"))}

File Types:
{string.Join("\n", stats.FileTypeList.Select(f => $"   - {f}"))}

Configuration:
   Max Concurrent Downloads: {stats.MaxConcurrentDownloads}
   Default Sources: {string.Join(", ", stats.DefaultSources)}
   Storage Capacity: 1.5 TB
   Output Directory: {OutputDirectory}
";
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to update statistics");
            }
        }

        private async Task UpdateOrganizationTree()
        {
            try
            {
                var tree = await _fileSystemService.GetOrganizationTreeAsync();
                
                OrganizationTree.Clear();
                foreach (var node in tree)
                {
                    OrganizationTree.Add(node);
                }
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Failed to update organization tree");
            }
        }

        private void OnDownloadProgressChanged(object? sender, DownloadProgressEventArgs e)
        {
            App.Current.Dispatcher.Invoke(() =>
            {
                DownloadSpeed = $"{e.SpeedKBPerSecond:F1} KB/s";
                OverallDownloadProgress = e.ProgressPercentage;
            });
        }

        private void OnDownloadStatusChanged(object? sender, DownloadStatusEventArgs e)
        {
            App.Current.Dispatcher.Invoke(() =>
            {
                CurrentStatus = e.Status;
                CurrentDownloadInfo = e.CurrentFile;
            });
        }

        private void OnSearchCompleted(object? sender, SearchCompletedEventArgs e)
        {
            App.Current.Dispatcher.Invoke(() =>
            {
                SearchStatus = $"COMPLETE: Found {e.ResultCount} items";
                ResultsSummary = $"Found {e.ResultCount} items from {string.Join(", ", e.Sources)}";
            });
        }

        private void UpdateProgressInfo(object? sender, EventArgs e)
        {
            if (OverallDownloadProgress > 0 && OverallDownloadProgress < 100)
            {
                var randomSpeed = new Random().NextDouble() * 500 + 100;
                DownloadSpeed = $"{randomSpeed:F1} KB/s";
            }
            
            UpdateActiveSourceCount();
        }

        protected override void OnPropertyChanged(PropertyChangedEventArgs e)
        {
            base.OnPropertyChanged(e);
            
            if (e.PropertyName == nameof(CurrentStatus))
            {
                _logger.LogDebug("Status changed: {Status}", CurrentStatus);
            }
        }
    }
}
