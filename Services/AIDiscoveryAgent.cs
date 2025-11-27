using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;
using Microsoft.Extensions.Logging;

namespace StoryDownloader.Services
{
    /// <summary>
    /// AI-powered content discovery agent that uses LLMs to:
    /// - Find new content sources and archives
    /// - Enhance search queries for better results
    /// - Categorize and tag content intelligently
    /// - Suggest related content and topics
    /// - Build and maintain a discovery database
    /// </summary>
    public class AIDiscoveryAgent
    {
        private readonly ILogger<AIDiscoveryAgent>? _logger;
        private readonly HttpClient _httpClient;
        private readonly string _lmStudioUrl;
        private readonly string _ollamaUrl;
        private readonly string _openAiKey;
        
        private readonly List<DiscoveredSource> _discoveredSources = new();
        private readonly int _recompileThreshold;

        public AIDiscoveryAgent(
            string lmStudioUrl = "http://192.168.0.3:1234",
            string ollamaUrl = "http://localhost:11434",
            string? openAiKey = null,
            int recompileThreshold = 50,
            ILogger<AIDiscoveryAgent>? logger = null)
        {
            _lmStudioUrl = lmStudioUrl;
            _ollamaUrl = ollamaUrl;
            _openAiKey = openAiKey ?? "";
            _recompileThreshold = recompileThreshold;
            _logger = logger;
            _httpClient = new HttpClient { Timeout = TimeSpan.FromMinutes(2) };
        }

        // ============================================================
        // AI-POWERED SEARCH ENHANCEMENT
        // ============================================================

        /// <summary>
        /// Use AI to expand a search query for better coverage
        /// </summary>
        public async Task<ExpandedQuery> ExpandSearchQueryAsync(string originalQuery, string context = "")
        {
            var prompt = $@"You are an expert librarian and archivist. Given a search query, generate expanded search terms to find more relevant content.

Original Query: {originalQuery}
Context: {context}

Generate:
1. Alternative phrasings of the query
2. Related topics and subjects
3. Author names commonly associated with this topic
4. Historical terms that might have been used
5. Academic/formal terms
6. Colloquial/informal terms

Respond in JSON format:
{{
    ""original"": ""the original query"",
    ""alternatives"": [""alt1"", ""alt2""],
    ""related_topics"": [""topic1"", ""topic2""],
    ""suggested_authors"": [""author1"", ""author2""],
    ""historical_terms"": [""old term1""],
    ""academic_terms"": [""formal term1""],
    ""colloquial_terms"": [""informal term1""],
    ""recommended_sources"": [""source1"", ""source2""]
}}";

            try
            {
                var response = await CallLLMAsync(prompt);
                return JsonSerializer.Deserialize<ExpandedQuery>(response) ?? new ExpandedQuery { Original = originalQuery };
            }
            catch (Exception ex)
            {
                _logger?.LogWarning(ex, "Failed to expand query with AI");
                return new ExpandedQuery { Original = originalQuery };
            }
        }

        /// <summary>
        /// Use AI to categorize and tag content
        /// </summary>
        public async Task<ContentClassification> ClassifyContentAsync(string title, string author, string description)
        {
            var prompt = $@"You are a professional librarian. Classify this content:

Title: {title}
Author: {author}
Description: {description}

Provide classification in JSON format:
{{
    ""primary_category"": ""Fiction/Non-Fiction/Poetry/Drama/Reference"",
    ""genre"": ""specific genre"",
    ""subgenres"": [""subgenre1"", ""subgenre2""],
    ""themes"": [""theme1"", ""theme2""],
    ""time_period"": ""when written or set"",
    ""target_audience"": ""adult/young adult/children/academic"",
    ""reading_level"": ""beginner/intermediate/advanced/academic"",
    ""tags"": [""tag1"", ""tag2"", ""tag3""],
    ""series_detection"": {{
        ""is_series"": true/false,
        ""series_name"": ""name if detected"",
        ""book_number"": null or number
    }},
    ""language"": ""en"",
    ""content_warnings"": []
}}";

            try
            {
                var response = await CallLLMAsync(prompt);
                return JsonSerializer.Deserialize<ContentClassification>(response) ?? new ContentClassification();
            }
            catch (Exception ex)
            {
                _logger?.LogWarning(ex, "Failed to classify content with AI");
                return new ContentClassification();
            }
        }

        /// <summary>
        /// Use AI to discover new content sources
        /// </summary>
        public async Task<List<DiscoveredSource>> DiscoverNewSourcesAsync(string topic)
        {
            var prompt = $@"You are an expert at finding digital archives and content repositories. For the topic ""{topic}"", suggest lesser-known but legitimate sources for downloading free, public domain content.

Focus on:
1. Digital libraries and archives
2. University repositories
3. Government archives
4. Non-profit organizations
5. Specialty collections
6. International archives

For each source, provide:
- Name
- URL
- Type of content available
- Whether it has an API
- Estimated quality (1-10)
- Any access restrictions

Respond in JSON array format:
[
    {{
        ""name"": ""Source Name"",
        ""url"": ""https://..."",
        ""content_types"": [""books"", ""audio""],
        ""has_api"": true,
        ""quality_score"": 8,
        ""access_notes"": ""any restrictions"",
        ""specialty"": ""what it specializes in""
    }}
]";

            try
            {
                var response = await CallLLMAsync(prompt);
                var sources = JsonSerializer.Deserialize<List<DiscoveredSource>>(response) ?? new List<DiscoveredSource>();
                
                // Add to discovery database
                foreach (var source in sources)
                {
                    source.DiscoveredAt = DateTime.UtcNow;
                    source.DiscoveredBy = "AI Agent";
                    source.Topic = topic;
                    
                    if (!_discoveredSources.Any(s => s.Url == source.Url))
                    {
                        _discoveredSources.Add(source);
                    }
                }

                // Check if we need to recompile
                if (_discoveredSources.Count >= _recompileThreshold)
                {
                    await RecompileSourceDatabaseAsync();
                }

                return sources;
            }
            catch (Exception ex)
            {
                _logger?.LogWarning(ex, "Failed to discover sources with AI");
                return new List<DiscoveredSource>();
            }
        }

        /// <summary>
        /// Use AI to find the true/canonical name of a work
        /// </summary>
        public async Task<TrueNameResult> FindTrueNameAsync(string messyTitle, string? author = null)
        {
            var prompt = $@"You are a bibliographic expert. Given a potentially messy or incomplete book title, determine the correct, canonical title.

Input Title: {messyTitle}
Author (if known): {author ?? "Unknown"}

Common issues to fix:
- Project Gutenberg prefixes
- Edition information in title
- Volume/part numbers mixed in
- OCR errors
- Abbreviated titles
- Missing subtitles

Respond in JSON:
{{
    ""original_input"": ""what was given"",
    ""canonical_title"": ""the correct, full title"",
    ""subtitle"": ""if there is one"",
    ""author_canonical"": ""correct author name"",
    ""is_series"": false,
    ""series_name"": null,
    ""series_number"": null,
    ""alternate_titles"": [""other known titles""],
    ""first_published"": 1900,
    ""confidence"": 0.95
}}";

            try
            {
                var response = await CallLLMAsync(prompt);
                return JsonSerializer.Deserialize<TrueNameResult>(response) ?? new TrueNameResult { OriginalInput = messyTitle };
            }
            catch (Exception ex)
            {
                _logger?.LogWarning(ex, "Failed to find true name with AI");
                return new TrueNameResult { OriginalInput = messyTitle, CanonicalTitle = messyTitle };
            }
        }

        /// <summary>
        /// Use AI to suggest optimal file organization
        /// </summary>
        public async Task<OrganizationSuggestion> SuggestOrganizationAsync(List<ContentItem> items)
        {
            var sampleTitles = string.Join("\n", items.Take(20).Select(i => $"- {i.Title} by {i.Author}"));
            
            var prompt = $@"You are a professional librarian organizing a digital collection. Given these sample items, suggest the optimal folder structure.

Sample Items:
{sampleTitles}

Suggest a folder hierarchy that:
1. Groups by broad category first
2. Then by genre/subject
3. Then by author (Last, First format)
4. Handles series properly
5. Has special folders for collections, audiobooks, etc.

Respond in JSON:
{{
    ""root_structure"": [
        ""Fiction"",
        ""Non-Fiction"",
        ""Poetry"",
        ""_AudioBooks"",
        ""_Collections"",
        ""_Metadata""
    ],
    ""genre_mappings"": {{
        ""fantasy"": ""Fiction/Fantasy"",
        ""mystery"": ""Fiction/Mystery""
    }},
    ""naming_convention"": ""description of file naming"",
    ""special_rules"": [
        ""rule 1"",
        ""rule 2""
    ]
}}";

            try
            {
                var response = await CallLLMAsync(prompt);
                return JsonSerializer.Deserialize<OrganizationSuggestion>(response) ?? new OrganizationSuggestion();
            }
            catch (Exception ex)
            {
                _logger?.LogWarning(ex, "Failed to get organization suggestion");
                return new OrganizationSuggestion();
            }
        }

        // ============================================================
        // LLM COMMUNICATION
        // ============================================================

        private async Task<string> CallLLMAsync(string prompt)
        {
            // Try LM Studio first (local, fastest)
            try
            {
                return await CallLMStudioAsync(prompt);
            }
            catch
            {
                _logger?.LogInformation("LM Studio unavailable, trying Ollama...");
            }

            // Try Ollama
            try
            {
                return await CallOllamaAsync(prompt);
            }
            catch
            {
                _logger?.LogInformation("Ollama unavailable, trying OpenAI...");
            }

            // Fall back to OpenAI if available
            if (!string.IsNullOrEmpty(_openAiKey))
            {
                return await CallOpenAIAsync(prompt);
            }

            throw new Exception("No LLM providers available");
        }

        private async Task<string> CallLMStudioAsync(string prompt)
        {
            var request = new
            {
                model = "local-model",
                messages = new[]
                {
                    new { role = "system", content = "You are a helpful AI assistant that responds in valid JSON format only." },
                    new { role = "user", content = prompt }
                },
                temperature = 0.3,
                max_tokens = 2000
            };

            var json = JsonSerializer.Serialize(request);
            var content = new StringContent(json, Encoding.UTF8, "application/json");
            
            var response = await _httpClient.PostAsync($"{_lmStudioUrl}/v1/chat/completions", content);
            response.EnsureSuccessStatusCode();
            
            var responseJson = await response.Content.ReadAsStringAsync();
            var result = JsonSerializer.Deserialize<JsonElement>(responseJson);
            
            return result.GetProperty("choices")[0].GetProperty("message").GetProperty("content").GetString() ?? "";
        }

        private async Task<string> CallOllamaAsync(string prompt)
        {
            var request = new
            {
                model = "llama3.1:70b",
                prompt = prompt,
                stream = false,
                format = "json"
            };

            var json = JsonSerializer.Serialize(request);
            var content = new StringContent(json, Encoding.UTF8, "application/json");
            
            var response = await _httpClient.PostAsync($"{_ollamaUrl}/api/generate", content);
            response.EnsureSuccessStatusCode();
            
            var responseJson = await response.Content.ReadAsStringAsync();
            var result = JsonSerializer.Deserialize<JsonElement>(responseJson);
            
            return result.GetProperty("response").GetString() ?? "";
        }

        private async Task<string> CallOpenAIAsync(string prompt)
        {
            var request = new
            {
                model = "gpt-4-turbo",
                messages = new[]
                {
                    new { role = "system", content = "You are a helpful AI assistant that responds in valid JSON format only." },
                    new { role = "user", content = prompt }
                },
                temperature = 0.3,
                max_tokens = 2000,
                response_format = new { type = "json_object" }
            };

            var json = JsonSerializer.Serialize(request);
            var content = new StringContent(json, Encoding.UTF8, "application/json");
            
            _httpClient.DefaultRequestHeaders.Authorization = 
                new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", _openAiKey);
            
            var response = await _httpClient.PostAsync("https://api.openai.com/v1/chat/completions", content);
            response.EnsureSuccessStatusCode();
            
            var responseJson = await response.Content.ReadAsStringAsync();
            var result = JsonSerializer.Deserialize<JsonElement>(responseJson);
            
            return result.GetProperty("choices")[0].GetProperty("message").GetProperty("content").GetString() ?? "";
        }

        // ============================================================
        // DATABASE MANAGEMENT
        // ============================================================

        private async Task RecompileSourceDatabaseAsync()
        {
            _logger?.LogInformation($"Recompiling source database with {_discoveredSources.Count} sources...");
            
            // Sort by quality and remove duplicates
            var compiled = _discoveredSources
                .GroupBy(s => s.Url)
                .Select(g => g.OrderByDescending(s => s.QualityScore).First())
                .OrderByDescending(s => s.QualityScore)
                .ToList();

            // Save to disk
            var dbPath = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                "StoryDownloader",
                "discovered_sources.json"
            );

            Directory.CreateDirectory(Path.GetDirectoryName(dbPath)!);
            var json = JsonSerializer.Serialize(compiled, new JsonSerializerOptions { WriteIndented = true });
            await File.WriteAllTextAsync(dbPath, json);

            _logger?.LogInformation($"Source database recompiled: {compiled.Count} unique sources");
        }

        public List<DiscoveredSource> GetDiscoveredSources() => _discoveredSources.ToList();
    }

    // ============================================================
    // DATA MODELS
    // ============================================================

    public class ExpandedQuery
    {
        public string Original { get; set; } = "";
        public List<string> Alternatives { get; set; } = new();
        public List<string> RelatedTopics { get; set; } = new();
        public List<string> SuggestedAuthors { get; set; } = new();
        public List<string> HistoricalTerms { get; set; } = new();
        public List<string> AcademicTerms { get; set; } = new();
        public List<string> ColloquialTerms { get; set; } = new();
        public List<string> RecommendedSources { get; set; } = new();
    }

    public class ContentClassification
    {
        public string PrimaryCategory { get; set; } = "";
        public string Genre { get; set; } = "";
        public List<string> Subgenres { get; set; } = new();
        public List<string> Themes { get; set; } = new();
        public string TimePeriod { get; set; } = "";
        public string TargetAudience { get; set; } = "";
        public string ReadingLevel { get; set; } = "";
        public List<string> Tags { get; set; } = new();
        public string Language { get; set; } = "en";
    }

    public class DiscoveredSource
    {
        public string Name { get; set; } = "";
        public string Url { get; set; } = "";
        public List<string> ContentTypes { get; set; } = new();
        public bool HasApi { get; set; }
        public double QualityScore { get; set; }
        public string AccessNotes { get; set; } = "";
        public string Specialty { get; set; } = "";
        public DateTime DiscoveredAt { get; set; }
        public string DiscoveredBy { get; set; } = "";
        public string Topic { get; set; } = "";
    }

    public class TrueNameResult
    {
        public string OriginalInput { get; set; } = "";
        public string CanonicalTitle { get; set; } = "";
        public string? Subtitle { get; set; }
        public string AuthorCanonical { get; set; } = "";
        public bool IsSeries { get; set; }
        public string? SeriesName { get; set; }
        public int? SeriesNumber { get; set; }
        public List<string> AlternateTitles { get; set; } = new();
        public int? FirstPublished { get; set; }
        public double Confidence { get; set; }
    }

    public class OrganizationSuggestion
    {
        public List<string> RootStructure { get; set; } = new();
        public Dictionary<string, string> GenreMappings { get; set; } = new();
        public string NamingConvention { get; set; } = "";
        public List<string> SpecialRules { get; set; } = new();
    }
}
