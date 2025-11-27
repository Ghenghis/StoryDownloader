using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace StoryDownloader.Services
{
    /// <summary>
    /// Loads configuration from .env.local file for all API keys and settings.
    /// </summary>
    public static class EnvironmentConfig
    {
        private static Dictionary<string, string> _config = new();
        private static bool _loaded = false;

        public static void Load(string? envPath = null)
        {
            if (_loaded) return;

            var paths = new[]
            {
                envPath,
                Path.Combine(AppDomain.CurrentDomain.BaseDirectory, ".env.local"),
                Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "..", "..", "..", ".env.local"),
                @"G:\Github\complete_story_project\StoryDownloader\.env.local"
            };

            foreach (var path in paths.Where(p => !string.IsNullOrEmpty(p)))
            {
                if (File.Exists(path))
                {
                    LoadFromFile(path!);
                    _loaded = true;
                    return;
                }
            }
        }

        private static void LoadFromFile(string path)
        {
            foreach (var line in File.ReadAllLines(path))
            {
                var trimmed = line.Trim();
                if (string.IsNullOrEmpty(trimmed) || trimmed.StartsWith("#")) continue;

                var idx = trimmed.IndexOf('=');
                if (idx > 0)
                {
                    var key = trimmed.Substring(0, idx).Trim();
                    var value = trimmed.Substring(idx + 1).Trim();
                    _config[key] = value;
                }
            }
        }

        public static string Get(string key, string defaultValue = "") 
            => _config.TryGetValue(key, out var val) ? val : defaultValue;

        // ============================================================
        // CLOUD AI PROVIDERS
        // ============================================================
        public static string OpenAIApiKey => Get("OPENAI_API_KEY");
        public static string AnthropicApiKey => Get("ANTHROPIC_API_KEY");
        public static string GoogleGeminiApiKey => Get("GOOGLE_GENERATIVE_AI_API_KEY");
        public static string HuggingFaceToken => Get("HUGGINGFACE_TOKEN");
        public static string BraveSearchApiKey => Get("BRAVE_SEARCH_API_KEY");
        public static string XAIApiKey => Get("XAI_API_KEY");

        // ============================================================
        // GITHUB TOKENS
        // ============================================================
        public static string GitHubToken => Get("GITHUB_TOKEN");
        public static string GitHubPAT1 => Get("GITHUB_PAT_1");
        public static string GitHubPAT2 => Get("GITHUB_PAT_2");

        // ============================================================
        // LOCAL AI PROVIDERS
        // ============================================================
        public static string LMStudioUrl => Get("LMSTUDIO_API_BASE_URL", "http://192.168.0.3:1234");
        public static string OllamaUrl => Get("OLLAMA_API_BASE_URL", "http://localhost:11434");
        public static string LMStudioDefaultModel => Get("LM_STUDIO_DEFAULT_MODEL", "qwen2.5-14b-instruct");
        public static string PrimaryLLMProvider => Get("PRIMARY_LLM_PROVIDER", "lmstudio");

        // ============================================================
        // GPU CONFIGURATION
        // ============================================================
        public static string GPUPrimary => Get("GPU_PRIMARY", "RTX_3090_TI");
        public static int GPUPrimaryVRAM => int.Parse(Get("GPU_PRIMARY_VRAM_GB", "24"));
        public static string GPUSecondary => Get("GPU_SECONDARY", "RTX_3060_12GB");
        public static int GPUSecondaryVRAM => int.Parse(Get("GPU_SECONDARY_VRAM_GB", "12"));
        public static int RAMTotalGB => int.Parse(Get("RAM_TOTAL_GB", "128"));
        public static bool UseGPU => Get("USE_GPU", "true").ToLower() == "true";

        // ============================================================
        // STORAGE PATHS
        // ============================================================
        public static string ModelsDir => Get("MODELS_DIR", @"G:\models");
        public static string DataDir => Get("DATA_DIR", @"G:\saga_data");
        public static string AudioOutputDir => Get("AUDIO_OUTPUT_DIR", @"G:\output\audio");
        public static string VideoOutputDir => Get("VIDEO_OUTPUT_DIR", @"G:\output\videos");
        public static string EbookOutputDir => Get("EBOOK_OUTPUT_DIR", @"G:\output\ebooks");
        public static string CacheDir => Get("CACHE_DIR", @"G:\cache");
        public static string LogsDir => Get("LOGS_DIR", @"G:\logs");
        public static string GitHubCacheDir => Get("GITHUB_CACHE_DIR", @"G:\cache\github");
        public static string HuggingFaceCacheDir => Get("HUGGINGFACE_CACHE_DIR", @"G:\cache\huggingface");

        // ============================================================
        // DATABASE
        // ============================================================
        public static string DatabaseUrl => Get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/saga_stories");
        public static string PostgresUser => Get("POSTGRES_USER", "postgres");
        public static string PostgresPassword => Get("POSTGRES_PASSWORD", "postgres");
        public static string RedisUrl => Get("CELERY_BROKER_URL", "redis://localhost:6379/0");

        // ============================================================
        // GENERATION SETTINGS
        // ============================================================
        public static double CreativityTemperature => double.Parse(Get("CREATIVITY_TEMPERATURE", "0.85"));
        public static int MaxTokensPerChapter => int.Parse(Get("MAX_TOKENS_PER_CHAPTER", "4000"));
        public static int DefaultContextWindow => int.Parse(Get("PREFERRED_CONTEXT_WINDOW", "12288"));

        // ============================================================
        // HELPER METHODS
        // ============================================================
        public static bool HasValidOpenAIKey() => !string.IsNullOrEmpty(OpenAIApiKey) && OpenAIApiKey.StartsWith("sk-");
        public static bool HasValidAnthropicKey() => !string.IsNullOrEmpty(AnthropicApiKey) && AnthropicApiKey.StartsWith("sk-ant-");
        public static bool HasValidGeminiKey() => !string.IsNullOrEmpty(GoogleGeminiApiKey) && GoogleGeminiApiKey.StartsWith("AIza");
        public static bool HasValidHuggingFaceToken() => !string.IsNullOrEmpty(HuggingFaceToken) && HuggingFaceToken.StartsWith("hf_");
        public static bool HasValidGitHubToken() => !string.IsNullOrEmpty(GitHubToken) && GitHubToken.StartsWith("ghp_");

        public static string GetSummary()
        {
            Load();
            return $@"
ENVIRONMENT CONFIGURATION LOADED
================================
Cloud AI Providers:
  - OpenAI: {(HasValidOpenAIKey() ? "CONFIGURED" : "NOT SET")}
  - Anthropic: {(HasValidAnthropicKey() ? "CONFIGURED" : "NOT SET")}
  - Google Gemini: {(HasValidGeminiKey() ? "CONFIGURED" : "NOT SET")}
  - HuggingFace: {(HasValidHuggingFaceToken() ? "CONFIGURED" : "NOT SET")}

Local AI Providers:
  - LM Studio: {LMStudioUrl} (Model: {LMStudioDefaultModel})
  - Ollama: {OllamaUrl}
  - Primary Provider: {PrimaryLLMProvider}

Hardware:
  - GPU 0: {GPUPrimary} ({GPUPrimaryVRAM}GB VRAM)
  - GPU 1: {GPUSecondary} ({GPUSecondaryVRAM}GB VRAM)
  - RAM: {RAMTotalGB}GB

Storage:
  - Models: {ModelsDir}
  - Data: {DataDir}
  - Cache: {CacheDir}

GitHub:
  - Token: {(HasValidGitHubToken() ? "CONFIGURED" : "NOT SET")}
";
        }
    }
}
