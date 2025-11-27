using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace StoryDownloader.Models
{
    /// <summary>
    /// Comprehensive application settings model with save/load/reset functionality.
    /// Supports all AI, automation, video, voice, and production features.
    /// </summary>
    public class AppSettings
    {
        public static readonly string SettingsPath = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            "StoryDownloader", "settings.json");

        public static readonly string DefaultSettingsPath = Path.Combine(
            AppDomain.CurrentDomain.BaseDirectory, "default_settings.json");

        // ============================================================
        // GENERAL SETTINGS
        // ============================================================
        public GeneralSettings General { get; set; } = new();

        // ============================================================
        // AI PROVIDER SETTINGS
        // ============================================================
        public AIProviderSettings AIProviders { get; set; } = new();

        // ============================================================
        // VIDEO GENERATION SETTINGS
        // ============================================================
        public VideoSettings Video { get; set; } = new();

        // ============================================================
        // VOICE & TTS SETTINGS
        // ============================================================
        public VoiceSettings Voice { get; set; } = new();

        // ============================================================
        // TRIBAL VOICE SETTINGS
        // ============================================================
        public TribalVoiceSettings TribalVoice { get; set; } = new();

        // ============================================================
        // CONTENT DISCOVERY SETTINGS
        // ============================================================
        public ContentDiscoverySettings ContentDiscovery { get; set; } = new();

        // ============================================================
        // AUTOMATION SETTINGS
        // ============================================================
        public AutomationSettings Automation { get; set; } = new();

        // ============================================================
        // YOUTUBE SETTINGS
        // ============================================================
        public YouTubeSettings YouTube { get; set; } = new();

        // ============================================================
        // HARDWARE SETTINGS
        // ============================================================
        public HardwareSettings Hardware { get; set; } = new();

        // ============================================================
        // STORAGE SETTINGS
        // ============================================================
        public StorageSettings Storage { get; set; } = new();

        // ============================================================
        // UI/UX SETTINGS
        // ============================================================
        public UISettings UI { get; set; } = new();

        // ============================================================
        // SAVE / LOAD / RESET METHODS
        // ============================================================

        public void Save()
        {
            try
            {
                var directory = Path.GetDirectoryName(SettingsPath);
                if (!Directory.Exists(directory))
                    Directory.CreateDirectory(directory!);

                var options = new JsonSerializerOptions { WriteIndented = true };
                var json = JsonSerializer.Serialize(this, options);
                File.WriteAllText(SettingsPath, json);
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"Failed to save settings: {ex.Message}");
            }
        }

        public void SaveAsDefault()
        {
            try
            {
                var options = new JsonSerializerOptions { WriteIndented = true };
                var json = JsonSerializer.Serialize(this, options);
                File.WriteAllText(DefaultSettingsPath, json);
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"Failed to save default settings: {ex.Message}");
            }
        }

        public static AppSettings Load()
        {
            try
            {
                if (File.Exists(SettingsPath))
                {
                    var json = File.ReadAllText(SettingsPath);
                    return JsonSerializer.Deserialize<AppSettings>(json) ?? new AppSettings();
                }
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"Failed to load settings: {ex.Message}");
            }
            return new AppSettings();
        }

        public static AppSettings LoadDefaults()
        {
            try
            {
                if (File.Exists(DefaultSettingsPath))
                {
                    var json = File.ReadAllText(DefaultSettingsPath);
                    return JsonSerializer.Deserialize<AppSettings>(json) ?? GetFactoryDefaults();
                }
            }
            catch { }
            return GetFactoryDefaults();
        }

        public static AppSettings GetFactoryDefaults()
        {
            return new AppSettings
            {
                General = new GeneralSettings
                {
                    Theme = "Native American",
                    DefaultTopic = "Native American Stories",
                    Language = "en-US",
                    AutoSave = true,
                    AutoSaveIntervalMinutes = 5
                },
                AIProviders = new AIProviderSettings
                {
                    PrimaryProvider = "lmstudio",
                    EnableFallback = true,
                    OpenAI = new OpenAISettings { Enabled = true, Model = "gpt-4o" },
                    Anthropic = new AnthropicSettings { Enabled = true, Model = "claude-3-opus" },
                    Google = new GoogleAISettings { Enabled = true, Model = "gemini-2.0-flash" },
                    XAI = new XAISettings { Enabled = true, Model = "grok-2" },
                    LMStudio = new LMStudioSettings { Enabled = true, Model = "qwen2.5-14b-instruct" }
                },
                Video = new VideoSettings
                {
                    DefaultProvider = "veo",
                    Resolution = "1080p",
                    FrameRate = 30,
                    Codec = "h264_nvenc"
                },
                Voice = new VoiceSettings
                {
                    PrimaryProvider = "openai",
                    Model = "tts-1-hd",
                    DefaultVoice = "onyx",
                    Speed = 1.0
                },
                TribalVoice = new TribalVoiceSettings
                {
                    Enabled = true,
                    DefaultProfile = "chief_elder",
                    DefaultTribe = "cherokee",
                    DialectStrength = 0.7,
                    SpeechPace = 0.85,
                    PitchDepth = 0.3,
                    BrokenEnglishLevel = 0.4
                }
            };
        }

        public void ResetToDefaults()
        {
            var defaults = LoadDefaults();
            General = defaults.General;
            AIProviders = defaults.AIProviders;
            Video = defaults.Video;
            Voice = defaults.Voice;
            TribalVoice = defaults.TribalVoice;
            ContentDiscovery = defaults.ContentDiscovery;
            Automation = defaults.Automation;
            YouTube = defaults.YouTube;
            Hardware = defaults.Hardware;
            Storage = defaults.Storage;
            UI = defaults.UI;
        }

        public void ResetToFactory()
        {
            var factory = GetFactoryDefaults();
            General = factory.General;
            AIProviders = factory.AIProviders;
            Video = factory.Video;
            Voice = factory.Voice;
            TribalVoice = factory.TribalVoice;
            ContentDiscovery = factory.ContentDiscovery;
            Automation = factory.Automation;
            YouTube = factory.YouTube;
            Hardware = factory.Hardware;
            Storage = factory.Storage;
            UI = factory.UI;
        }
    }

    // ============================================================
    // SETTINGS SUB-CLASSES
    // ============================================================

    public class GeneralSettings
    {
        public string Theme { get; set; } = "Native American";
        public string DefaultTopic { get; set; } = "Native American Stories";
        public string Language { get; set; } = "en-US";
        public bool AutoSave { get; set; } = true;
        public int AutoSaveIntervalMinutes { get; set; } = 5;
        public bool StartMinimized { get; set; } = false;
        public bool MinimizeToTray { get; set; } = true;
        public bool ShowNotifications { get; set; } = true;
        public bool PlaySounds { get; set; } = false;
        public string DateFormat { get; set; } = "yyyy-MM-dd";
        public string TimeFormat { get; set; } = "HH:mm:ss";
    }

    public class AIProviderSettings
    {
        public string PrimaryProvider { get; set; } = "lmstudio";
        public string FallbackProvider { get; set; } = "openai";
        public bool EnableFallback { get; set; } = true;
        public int TimeoutSeconds { get; set; } = 120;
        public int MaxRetries { get; set; } = 3;
        public double Temperature { get; set; } = 0.85;
        public int MaxTokens { get; set; } = 4000;

        public OpenAISettings OpenAI { get; set; } = new();
        public AnthropicSettings Anthropic { get; set; } = new();
        public GoogleAISettings Google { get; set; } = new();
        public XAISettings XAI { get; set; } = new();
        public LMStudioSettings LMStudio { get; set; } = new();
        public OllamaSettings Ollama { get; set; } = new();
    }

    public class OpenAISettings
    {
        public bool Enabled { get; set; } = true;
        public string ApiKey { get; set; } = "";
        public string Model { get; set; } = "gpt-4o";
        public string TTSModel { get; set; } = "tts-1-hd";
        public string TTSVoice { get; set; } = "onyx";
        public string ImageModel { get; set; } = "dall-e-3";
        public bool UseSora { get; set; } = true;
        public string SoraModel { get; set; } = "sora-2";
        public bool UseRealtime { get; set; } = true;
    }

    public class AnthropicSettings
    {
        public bool Enabled { get; set; } = true;
        public string ApiKey { get; set; } = "";
        public string Model { get; set; } = "claude-3-opus-20240229";
        public int MaxTokens { get; set; } = 4096;
    }

    public class GoogleAISettings
    {
        public bool Enabled { get; set; } = true;
        public string ApiKey { get; set; } = "";
        public string Model { get; set; } = "gemini-2.0-flash";
        public bool UseVeo { get; set; } = true;
        public string VeoModel { get; set; } = "veo-3.1-generate-preview";
        public bool UseImagen { get; set; } = true;
    }

    public class XAISettings
    {
        public bool Enabled { get; set; } = true;
        public string ApiKey { get; set; } = "";
        public string Model { get; set; } = "grok-2";
        public bool UseForFactCheck { get; set; } = true;
        public bool UseForResearch { get; set; } = true;
    }

    public class LMStudioSettings
    {
        public bool Enabled { get; set; } = true;
        public string BaseUrl { get; set; } = "http://192.168.0.3:1234";
        public string Model { get; set; } = "qwen2.5-14b-instruct";
        public List<string> FallbackModels { get; set; } = new() { "mistral-7b-instruct", "llama-3.1-8b" };
        public int ContextWindow { get; set; } = 12288;
    }

    public class OllamaSettings
    {
        public bool Enabled { get; set; } = true;
        public string BaseUrl { get; set; } = "http://localhost:11434";
        public string Model { get; set; } = "llama3.1:70b";
        public int ContextWindow { get; set; } = 8192;
    }

    public class VideoSettings
    {
        public string DefaultProvider { get; set; } = "veo";
        public string FallbackProvider { get; set; } = "sora";
        public string Resolution { get; set; } = "1080p";
        public string AspectRatio { get; set; } = "16:9";
        public int FrameRate { get; set; } = 30;
        public string Bitrate { get; set; } = "5M";
        public string Codec { get; set; } = "h264_nvenc";
        public bool UseGPUEncoding { get; set; } = true;
        public int DefaultDurationSeconds { get; set; } = 10;
        public bool IncludeAudio { get; set; } = true;
        public string CinematicStyle { get; set; } = "documentary";

        // Sora Settings
        public SoraSettings Sora { get; set; } = new();
        // Veo Settings
        public VeoSettings Veo { get; set; } = new();
    }

    public class SoraSettings
    {
        public bool Enabled { get; set; } = true;
        public string Model { get; set; } = "sora-2";
        public int MaxDuration { get; set; } = 20;
        public bool IncludeAudio { get; set; } = true;
        public string DefaultStyle { get; set; } = "cinematic";
    }

    public class VeoSettings
    {
        public bool Enabled { get; set; } = true;
        public string Model { get; set; } = "veo-3.1-generate-preview";
        public string FastModel { get; set; } = "veo-3.1-fast";
        public int MaxDuration { get; set; } = 10;
        public int MaxReferenceImages { get; set; } = 3;
        public bool SceneExtension { get; set; } = true;
        public bool FirstLastFrame { get; set; } = true;
    }

    public class VoiceSettings
    {
        public string PrimaryProvider { get; set; } = "openai";
        public string FallbackProvider { get; set; } = "elevenlabs";
        public string Model { get; set; } = "tts-1-hd";
        public string DefaultVoice { get; set; } = "onyx";
        public double Speed { get; set; } = 1.0;
        public string OutputFormat { get; set; } = "mp3";
        public int SampleRate { get; set; } = 44100;
        public int Bitrate { get; set; } = 192;

        // ElevenLabs
        public ElevenLabsSettings ElevenLabs { get; set; } = new();
    }

    public class ElevenLabsSettings
    {
        public bool Enabled { get; set; } = false;
        public string ApiKey { get; set; } = "";
        public string Model { get; set; } = "eleven_multilingual_v2";
        public double Stability { get; set; } = 0.5;
        public double SimilarityBoost { get; set; } = 0.75;
        public double Style { get; set; } = 0.35;
        public bool SpeakerBoost { get; set; } = true;
    }

    public class TribalVoiceSettings
    {
        public bool Enabled { get; set; } = true;
        public string DefaultProfile { get; set; } = "chief_elder";
        public string DefaultTribe { get; set; } = "cherokee";

        // Dialect Settings (0.0 - 1.0)
        public double DialectStrength { get; set; } = 0.7;
        public double SpeechPace { get; set; } = 0.85;
        public double PitchDepth { get; set; } = 0.3;
        public double BrokenEnglishLevel { get; set; } = 0.4;
        public double Reverb { get; set; } = 0.2;

        // Speech Pattern Options
        public bool DropArticles { get; set; } = true;
        public bool SimplifyTense { get; set; } = true;
        public bool AddTribalExpressions { get; set; } = true;
        public bool BreathSounds { get; set; } = true;

        // Available profiles and tribes
        public List<string> AvailableProfiles { get; set; } = new()
        {
            "chief_elder", "medicine_man", "war_chief", "tribal_elder",
            "apache_warrior", "sioux_brave", "comanche_scout",
            "cherokee_storyteller", "navajo_narrator", "lakota_historian",
            "wise_grandmother", "medicine_woman"
        };

        public List<string> AvailableTribes { get; set; } = new()
        {
            "cherokee", "sioux", "apache", "navajo", "lakota", "comanche"
        };
    }

    public class ContentDiscoverySettings
    {
        public bool EnableInternetArchive { get; set; } = true;
        public bool EnableProjectGutenberg { get; set; } = true;
        public bool EnableOpenLibrary { get; set; } = true;
        public bool EnableLibriVox { get; set; } = true;
        public bool EnableStandardEbooks { get; set; } = true;
        public bool EnableFadedPage { get; set; } = true;
        public bool EnableManyBooks { get; set; } = true;
        public bool EnableHuggingFace { get; set; } = true;
        public bool EnableGitHub { get; set; } = true;
        public bool EnableBraveSearch { get; set; } = true;

        public int ContentPriorityAudio { get; set; } = 1;
        public int ContentPriorityVideo { get; set; } = 2;
        public int ContentPriorityEbook { get; set; } = 3;
        public int ContentPriorityText { get; set; } = 4;

        public int MaxResultsPerSource { get; set; } = 50;
        public int RequestDelayMs { get; set; } = 1000;
        public bool RespectRobotsTxt { get; set; } = true;
        public bool RotateUserAgent { get; set; } = true;
    }

    public class AutomationSettings
    {
        public bool EnableAutoDownload { get; set; } = false;
        public bool EnableAutoOrganize { get; set; } = true;
        public bool EnableAutoDeduplicate { get; set; } = true;
        public bool EnableParallelDownloads { get; set; } = true;
        public int MaxParallelDownloads { get; set; } = 4;
        public bool EnableResumeFailed { get; set; } = true;
        public bool EnableAutoVideoGeneration { get; set; } = false;
        public bool EnableAutoYouTubeUpload { get; set; } = false;
        public bool EnableScheduledTasks { get; set; } = true;

        // Batch Processing
        public int BatchSize { get; set; } = 10;
        public int BatchDelayMinutes { get; set; } = 5;
        public bool ProcessOvernightOnly { get; set; } = false;
        public string OvernightStartTime { get; set; } = "22:00";
        public string OvernightEndTime { get; set; } = "06:00";
    }

    public class YouTubeSettings
    {
        public string ChannelId { get; set; } = "";
        public string ClientId { get; set; } = "";
        public string ClientSecret { get; set; } = "";
        public string ProjectId { get; set; } = "";
        public string ClientSecretsFile { get; set; } = "";

        public bool AutoGenerateThumbnails { get; set; } = true;
        public bool AutoGenerateChapters { get; set; } = true;
        public bool UseOptimalTiming { get; set; } = true;
        public string DefaultCategory { get; set; } = "Education";
        public string DefaultPrivacy { get; set; } = "private";
        public List<string> DefaultTags { get; set; } = new()
        {
            "Native American", "Indigenous", "Stories", "History", "Culture"
        };
    }

    public class HardwareSettings
    {
        public string PrimaryGPU { get; set; } = "RTX_3090_TI";
        public int PrimaryGPUVRAM { get; set; } = 24;
        public string SecondaryGPU { get; set; } = "RTX_3060_12GB";
        public int SecondaryGPUVRAM { get; set; } = 12;
        public int TotalRAM { get; set; } = 128;
        public bool UseGPU { get; set; } = true;
        public string PrimaryGPUDevice { get; set; } = "cuda:0";
        public string SecondaryGPUDevice { get; set; } = "cuda:1";

        // VRAM Allocation
        public string VRAMStoryGeneration { get; set; } = "16GB";
        public string VRAMImageGeneration { get; set; } = "12GB";
        public string VRAMVideoEncoding { get; set; } = "8GB";
        public string VRAMTTSProcessing { get; set; } = "4GB";

        // Performance
        public int WorkerProcesses { get; set; } = 4;
        public int ThreadsPerWorker { get; set; } = 8;
        public int MaxMemoryPerSagaGB { get; set; } = 32;
        public bool EnableGPUMemoryPooling { get; set; } = true;
    }

    public class StorageSettings
    {
        public string DataDirectory { get; set; } = @"G:\saga_data";
        public string AudioOutputDirectory { get; set; } = @"G:\output\audio";
        public string VideoOutputDirectory { get; set; } = @"G:\output\videos";
        public string EbookOutputDirectory { get; set; } = @"G:\output\ebooks";
        public string CacheDirectory { get; set; } = @"G:\cache";
        public string LogsDirectory { get; set; } = @"G:\logs";
        public string ModelsDirectory { get; set; } = @"G:\models";

        public long MaxCacheSizeGB { get; set; } = 50;
        public bool AutoCleanCache { get; set; } = true;
        public int CacheRetentionDays { get; set; } = 30;
    }

    public class UISettings
    {
        public string ColorTheme { get; set; } = "Dark";
        public string AccentColor { get; set; } = "#D2691E"; // Native American tan
        public double FontScale { get; set; } = 1.0;
        public bool ShowAdvancedOptions { get; set; } = true;
        public bool CompactMode { get; set; } = false;
        public bool AnimationsEnabled { get; set; } = true;
        public int RefreshIntervalMs { get; set; } = 500;
        public bool ShowSystemTrayIcon { get; set; } = true;
        public bool RememberWindowPosition { get; set; } = true;
        public double WindowWidth { get; set; } = 1600;
        public double WindowHeight { get; set; } = 900;
    }
}
