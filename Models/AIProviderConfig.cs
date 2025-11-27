using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.CompilerServices;

namespace StoryDownloader.Models
{
    /// <summary>
    /// AI Provider configuration for automated content discovery and processing.
    /// Supports cloud providers and local GPU-accelerated inference.
    /// </summary>
    public class AIProviderConfig : INotifyPropertyChanged
    {
        public event PropertyChangedEventHandler? PropertyChanged;

        // ============================================================
        // CLOUD AI PROVIDERS
        // ============================================================
        
        private bool _useOpenAI = false;
        public bool UseOpenAI
        {
            get => _useOpenAI;
            set { _useOpenAI = value; OnPropertyChanged(); }
        }

        private string _openAIApiKey = string.Empty;
        public string OpenAIApiKey
        {
            get => _openAIApiKey;
            set { _openAIApiKey = value; OnPropertyChanged(); }
        }

        private string _openAIModel = "gpt-4-turbo";
        public string OpenAIModel
        {
            get => _openAIModel;
            set { _openAIModel = value; OnPropertyChanged(); }
        }

        private bool _useAnthropic = false;
        public bool UseAnthropic
        {
            get => _useAnthropic;
            set { _useAnthropic = value; OnPropertyChanged(); }
        }

        private string _anthropicApiKey = string.Empty;
        public string AnthropicApiKey
        {
            get => _anthropicApiKey;
            set { _anthropicApiKey = value; OnPropertyChanged(); }
        }

        private string _anthropicModel = "claude-3-5-sonnet-20241022";
        public string AnthropicModel
        {
            get => _anthropicModel;
            set { _anthropicModel = value; OnPropertyChanged(); }
        }

        private bool _useGoogleGemini = false;
        public bool UseGoogleGemini
        {
            get => _useGoogleGemini;
            set { _useGoogleGemini = value; OnPropertyChanged(); }
        }

        private string _geminiApiKey = string.Empty;
        public string GeminiApiKey
        {
            get => _geminiApiKey;
            set { _geminiApiKey = value; OnPropertyChanged(); }
        }

        private string _geminiModel = "gemini-1.5-pro";
        public string GeminiModel
        {
            get => _geminiModel;
            set { _geminiModel = value; OnPropertyChanged(); }
        }

        // ============================================================
        // LOCAL AI PROVIDERS - GPU Accelerated
        // ============================================================

        private bool _useLMStudio = true;
        public bool UseLMStudio
        {
            get => _useLMStudio;
            set { _useLMStudio = value; OnPropertyChanged(); }
        }

        private string _lmStudioUrl = "http://localhost:1234/v1";
        public string LMStudioUrl
        {
            get => _lmStudioUrl;
            set { _lmStudioUrl = value; OnPropertyChanged(); }
        }

        private bool _useOllama = true;
        public bool UseOllama
        {
            get => _useOllama;
            set { _useOllama = value; OnPropertyChanged(); }
        }

        private string _ollamaUrl = "http://localhost:11434";
        public string OllamaUrl
        {
            get => _ollamaUrl;
            set { _ollamaUrl = value; OnPropertyChanged(); }
        }

        private string _ollamaModel = "llama3.1:70b";
        public string OllamaModel
        {
            get => _ollamaModel;
            set { _ollamaModel = value; OnPropertyChanged(); }
        }

        // ============================================================
        // GPU CONFIGURATION - RTX 3090 Ti + RTX 3060 12GB
        // ============================================================

        private bool _useGPU0 = true; // RTX 3090 Ti
        public bool UseGPU0
        {
            get => _useGPU0;
            set { _useGPU0 = value; OnPropertyChanged(); }
        }

        private string _gpu0Name = "RTX 3090 Ti (24GB)";
        public string GPU0Name
        {
            get => _gpu0Name;
            set { _gpu0Name = value; OnPropertyChanged(); }
        }

        private bool _useGPU1 = true; // RTX 3060 12GB
        public bool UseGPU1
        {
            get => _useGPU1;
            set { _useGPU1 = value; OnPropertyChanged(); }
        }

        private string _gpu1Name = "RTX 3060 (12GB)";
        public string GPU1Name
        {
            get => _gpu1Name;
            set { _gpu1Name = value; OnPropertyChanged(); }
        }

        private GPUMode _gpuMode = GPUMode.Separate;
        public GPUMode GPUMode
        {
            get => _gpuMode;
            set { _gpuMode = value; OnPropertyChanged(); }
        }

        // ============================================================
        // SCRAPING CONFIGURATION
        // ============================================================

        private bool _useProxy = false;
        public bool UseProxy
        {
            get => _useProxy;
            set { _useProxy = value; OnPropertyChanged(); }
        }

        private string _proxyList = string.Empty;
        public string ProxyList
        {
            get => _proxyList;
            set { _proxyList = value; OnPropertyChanged(); }
        }

        private bool _rotateUserAgent = true;
        public bool RotateUserAgent
        {
            get => _rotateUserAgent;
            set { _rotateUserAgent = value; OnPropertyChanged(); }
        }

        private int _requestDelayMs = 1000;
        public int RequestDelayMs
        {
            get => _requestDelayMs;
            set { _requestDelayMs = value; OnPropertyChanged(); }
        }

        private bool _respectRobotsTxt = true;
        public bool RespectRobotsTxt
        {
            get => _respectRobotsTxt;
            set { _respectRobotsTxt = value; OnPropertyChanged(); }
        }

        // ============================================================
        // DATABASE CONFIGURATION
        // ============================================================

        private int _newSourceThreshold = 50;
        public int NewSourceThreshold
        {
            get => _newSourceThreshold;
            set { _newSourceThreshold = value; OnPropertyChanged(); }
        }

        private bool _autoRecompileDatabase = true;
        public bool AutoRecompileDatabase
        {
            get => _autoRecompileDatabase;
            set { _autoRecompileDatabase = value; OnPropertyChanged(); }
        }

        private string _databasePath = @"G:\StoryDownloads\sources.db";
        public string DatabasePath
        {
            get => _databasePath;
            set { _databasePath = value; OnPropertyChanged(); }
        }

        protected void OnPropertyChanged([CallerMemberName] string? propertyName = null)
        {
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(propertyName));
        }
    }

    public enum GPUMode
    {
        Separate,       // Use GPUs separately for multi-tasking
        Combined,       // Combine for larger models
        GPU0Only,       // RTX 3090 Ti only
        GPU1Only        // RTX 3060 only
    }

    /// <summary>
    /// Discovered source entry for the AI-managed database
    /// </summary>
    public class DiscoveredSource
    {
        public int Id { get; set; }
        public string Url { get; set; } = string.Empty;
        public string Name { get; set; } = string.Empty;
        public string Category { get; set; } = string.Empty;
        public string[] SupportedFormats { get; set; } = Array.Empty<string>();
        public double QualityScore { get; set; }
        public int ContentCount { get; set; }
        public DateTime DiscoveredAt { get; set; }
        public DateTime LastScraped { get; set; }
        public bool IsActive { get; set; }
        public string DiscoveredBy { get; set; } = string.Empty; // AI provider that found it
        public Dictionary<string, object> Metadata { get; set; } = new();
    }

    /// <summary>
    /// Real-time statistics for monitoring
    /// </summary>
    public class RealTimeStats : INotifyPropertyChanged
    {
        public event PropertyChangedEventHandler? PropertyChanged;

        private int _itemsProcessed;
        public int ItemsProcessed
        {
            get => _itemsProcessed;
            set { _itemsProcessed = value; OnPropertyChanged(); }
        }

        private int _itemsQueued;
        public int ItemsQueued
        {
            get => _itemsQueued;
            set { _itemsQueued = value; OnPropertyChanged(); }
        }

        private double _downloadSpeedMBps;
        public double DownloadSpeedMBps
        {
            get => _downloadSpeedMBps;
            set { _downloadSpeedMBps = value; OnPropertyChanged(); }
        }

        private long _totalBytesDownloaded;
        public long TotalBytesDownloaded
        {
            get => _totalBytesDownloaded;
            set { _totalBytesDownloaded = value; OnPropertyChanged(); }
        }

        private int _activeConnections;
        public int ActiveConnections
        {
            get => _activeConnections;
            set { _activeConnections = value; OnPropertyChanged(); }
        }

        private int _errorsCount;
        public int ErrorsCount
        {
            get => _errorsCount;
            set { _errorsCount = value; OnPropertyChanged(); }
        }

        private string _currentOperation = "Idle";
        public string CurrentOperation
        {
            get => _currentOperation;
            set { _currentOperation = value; OnPropertyChanged(); }
        }

        private string _activeAIProvider = "None";
        public string ActiveAIProvider
        {
            get => _activeAIProvider;
            set { _activeAIProvider = value; OnPropertyChanged(); }
        }

        private double _gpu0Usage;
        public double GPU0Usage
        {
            get => _gpu0Usage;
            set { _gpu0Usage = value; OnPropertyChanged(); }
        }

        private double _gpu1Usage;
        public double GPU1Usage
        {
            get => _gpu1Usage;
            set { _gpu1Usage = value; OnPropertyChanged(); }
        }

        private int _sourcesDiscovered;
        public int SourcesDiscovered
        {
            get => _sourcesDiscovered;
            set { _sourcesDiscovered = value; OnPropertyChanged(); }
        }

        private int _newSourcesPending;
        public int NewSourcesPending
        {
            get => _newSourcesPending;
            set { _newSourcesPending = value; OnPropertyChanged(); }
        }

        protected void OnPropertyChanged([CallerMemberName] string? propertyName = null)
        {
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(propertyName));
        }
    }
}
