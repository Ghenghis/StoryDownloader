using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;

namespace StoryDownloader.Services
{
    /// <summary>
    /// Smart file organization system with intelligent naming, categorization,
    /// duplicate detection, and professional filing structure.
    /// </summary>
    public class SmartOrganizer
    {
        // ============================================================
        // PROFESSIONAL FILING SYSTEM STRUCTURE
        // ============================================================
        // G:\StoryDownloads\
        // ├── [Category]\                    (Fiction, Non-Fiction, Poetry, etc.)
        // │   ├── [Genre]\                   (Fantasy, Mystery, History, etc.)
        // │   │   ├── [Author Last, First]\  (Alphabetical by author)
        // │   │   │   ├── [Series Name]\     (If part of series)
        // │   │   │   │   ├── 01 - Title.epub
        // │   │   │   │   └── 02 - Title.epub
        // │   │   │   └── Standalone\
        // │   │   │       └── Title.epub
        // ├── _Collections\                  (Anthologies, compilations)
        // ├── _AudioBooks\                   (LibriVox, audio content)
        // ├── _Datasets\                     (ML/AI datasets)
        // ├── _Archives\                     (Raw archive downloads)
        // ├── _Duplicates\                   (Detected duplicates, for review)
        // └── _Metadata\                     (JSON metadata files)

        private static readonly Dictionary<string, string> GenreMappings = new()
        {
            // Fiction genres
            ["fantasy"] = "Fiction/Fantasy",
            ["science fiction"] = "Fiction/Science Fiction",
            ["sci-fi"] = "Fiction/Science Fiction",
            ["mystery"] = "Fiction/Mystery",
            ["thriller"] = "Fiction/Thriller",
            ["romance"] = "Fiction/Romance",
            ["horror"] = "Fiction/Horror",
            ["adventure"] = "Fiction/Adventure",
            ["historical fiction"] = "Fiction/Historical",
            ["literary fiction"] = "Fiction/Literary",
            ["young adult"] = "Fiction/Young Adult",
            ["children"] = "Fiction/Children",
            
            // Non-fiction
            ["biography"] = "Non-Fiction/Biography",
            ["history"] = "Non-Fiction/History",
            ["science"] = "Non-Fiction/Science",
            ["philosophy"] = "Non-Fiction/Philosophy",
            ["religion"] = "Non-Fiction/Religion",
            ["self-help"] = "Non-Fiction/Self-Help",
            ["travel"] = "Non-Fiction/Travel",
            ["true crime"] = "Non-Fiction/True Crime",
            
            // Special categories
            ["poetry"] = "Poetry",
            ["drama"] = "Drama",
            ["essays"] = "Essays",
            ["mythology"] = "Mythology & Folklore",
            ["folklore"] = "Mythology & Folklore",
            ["native american"] = "Indigenous Literature/Native American",
            ["indigenous"] = "Indigenous Literature",
            
            // Academic
            ["academic"] = "Academic",
            ["research"] = "Academic/Research",
            ["textbook"] = "Academic/Textbooks",
        };

        private static readonly Dictionary<string, string> FormatExtensions = new()
        {
            ["epub"] = ".epub",
            ["mobi"] = ".mobi",
            ["pdf"] = ".pdf",
            ["txt"] = ".txt",
            ["html"] = ".html",
            ["azw3"] = ".azw3",
            ["mp3"] = ".mp3",
            ["m4b"] = ".m4b",
            ["ogg"] = ".ogg",
        };

        /// <summary>
        /// Generate a smart, professional file name from content metadata
        /// </summary>
        public string GenerateSmartFileName(ContentItem item)
        {
            var sb = new StringBuilder();

            // If part of series, prepend series number
            if (item.SeriesNumber.HasValue && !string.IsNullOrEmpty(item.Series))
            {
                sb.Append($"{item.SeriesNumber:D2} - ");
            }

            // Clean and format title
            var cleanTitle = CleanTitle(item.TrueName ?? item.Title);
            sb.Append(cleanTitle);

            // Add author if not in path
            if (!string.IsNullOrEmpty(item.Author) && item.Author != "Unknown")
            {
                var authorShort = GetAuthorShortName(item.Author);
                sb.Append($" ({authorShort})");
            }

            // Add year if available
            if (item.FirstPublishYear > 0)
            {
                sb.Append($" [{item.FirstPublishYear}]");
            }

            return SanitizeFileName(sb.ToString());
        }

        /// <summary>
        /// Determine the optimal organization path for content
        /// </summary>
        public string DetermineOrganizationPath(ContentItem item)
        {
            var pathParts = new List<string>();

            // 1. Determine main category based on subjects and content type
            var category = DetermineCategory(item);
            pathParts.Add(category);

            // 2. Add author folder (Last, First format)
            if (!string.IsNullOrEmpty(item.Author) && item.Author != "Unknown")
            {
                var authorFolder = FormatAuthorFolder(item.Author);
                pathParts.Add(authorFolder);
            }
            else
            {
                pathParts.Add("_Unknown Author");
            }

            // 3. Add series folder if applicable
            if (!string.IsNullOrEmpty(item.Series))
            {
                var seriesFolder = SanitizeFileName(item.Series);
                pathParts.Add(seriesFolder);
            }

            return Path.Combine(pathParts.ToArray());
        }

        private string DetermineCategory(ContentItem item)
        {
            // Check subjects for genre matches
            foreach (var subject in item.Subjects)
            {
                var lowerSubject = subject.ToLower();
                foreach (var mapping in GenreMappings)
                {
                    if (lowerSubject.Contains(mapping.Key))
                    {
                        return mapping.Value;
                    }
                }
            }

            // Check title and description for clues
            var searchText = $"{item.Title} {item.Description}".ToLower();
            foreach (var mapping in GenreMappings)
            {
                if (searchText.Contains(mapping.Key))
                {
                    return mapping.Value;
                }
            }

            // Check media type
            if (item.MediaType == "audio")
            {
                return "_AudioBooks";
            }

            // Default to general fiction
            return "Fiction/General";
        }

        private string FormatAuthorFolder(string author)
        {
            // Convert "First Last" to "Last, First"
            var parts = author.Trim().Split(' ', StringSplitOptions.RemoveEmptyEntries);
            
            if (parts.Length == 0) return "_Unknown Author";
            if (parts.Length == 1) return SanitizeFileName(parts[0]);
            
            var lastName = parts[^1];
            var firstName = string.Join(" ", parts.Take(parts.Length - 1));
            
            return SanitizeFileName($"{lastName}, {firstName}");
        }

        private string GetAuthorShortName(string author)
        {
            var parts = author.Trim().Split(' ', StringSplitOptions.RemoveEmptyEntries);
            if (parts.Length == 0) return "";
            return parts[^1]; // Return last name
        }

        private string CleanTitle(string title)
        {
            if (string.IsNullOrEmpty(title)) return "Untitled";

            // Remove common prefixes
            var prefixes = new[] { "The Project Gutenberg eBook of ", "The Project Gutenberg EBook of ", "Project Gutenberg's " };
            foreach (var prefix in prefixes)
            {
                if (title.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                {
                    title = title.Substring(prefix.Length);
                }
            }

            // Remove trailing info in parentheses if it's metadata
            title = Regex.Replace(title, @"\s*\([^)]*edition[^)]*\)\s*$", "", RegexOptions.IgnoreCase);
            title = Regex.Replace(title, @"\s*\([^)]*volume[^)]*\)\s*$", "", RegexOptions.IgnoreCase);

            // Capitalize properly
            title = ToTitleCase(title.Trim());

            return title;
        }

        private string ToTitleCase(string text)
        {
            if (string.IsNullOrEmpty(text)) return text;
            
            var words = text.Split(' ');
            var result = new List<string>();
            var lowercaseWords = new HashSet<string> { "a", "an", "the", "and", "but", "or", "for", "nor", "on", "at", "to", "by", "of", "in" };

            for (int i = 0; i < words.Length; i++)
            {
                var word = words[i].ToLower();
                
                // Always capitalize first and last word
                if (i == 0 || i == words.Length - 1 || !lowercaseWords.Contains(word))
                {
                    if (word.Length > 0)
                    {
                        word = char.ToUpper(word[0]) + word.Substring(1);
                    }
                }
                
                result.Add(word);
            }

            return string.Join(" ", result);
        }

        private string SanitizeFileName(string name)
        {
            if (string.IsNullOrEmpty(name)) return "Unknown";

            // Remove invalid characters
            var invalid = Path.GetInvalidFileNameChars();
            foreach (var c in invalid)
            {
                name = name.Replace(c, '_');
            }

            // Replace other problematic characters
            name = name.Replace(":", " -");
            name = name.Replace("\"", "'");
            name = name.Replace("?", "");
            name = name.Replace("*", "");

            // Trim and limit length
            name = name.Trim();
            if (name.Length > 200) name = name.Substring(0, 200);

            return name;
        }

        /// <summary>
        /// Generate complete file path for a content item
        /// </summary>
        public string GetFullFilePath(ContentItem item, string baseDirectory, string format = "epub")
        {
            var orgPath = DetermineOrganizationPath(item);
            var fileName = GenerateSmartFileName(item);
            var extension = FormatExtensions.GetValueOrDefault(format.ToLower(), $".{format}");
            
            return Path.Combine(baseDirectory, orgPath, fileName + extension);
        }

        /// <summary>
        /// Create the directory structure for a file
        /// </summary>
        public void EnsureDirectoryExists(string filePath)
        {
            var directory = Path.GetDirectoryName(filePath);
            if (!string.IsNullOrEmpty(directory) && !Directory.Exists(directory))
            {
                Directory.CreateDirectory(directory);
            }
        }

        /// <summary>
        /// Generate a metadata JSON file alongside the content
        /// </summary>
        public async Task SaveMetadataAsync(ContentItem item, string contentFilePath)
        {
            var metadataPath = Path.ChangeExtension(contentFilePath, ".meta.json");
            var json = System.Text.Json.JsonSerializer.Serialize(item, new System.Text.Json.JsonSerializerOptions 
            { 
                WriteIndented = true 
            });
            await File.WriteAllTextAsync(metadataPath, json);
        }
    }

    /// <summary>
    /// Duplicate detection using content fingerprinting and fuzzy matching
    /// </summary>
    public class DuplicateDetector
    {
        private readonly Dictionary<string, ContentItem> _contentHashes = new();
        private readonly Dictionary<string, List<ContentItem>> _titleIndex = new();

        /// <summary>
        /// Find duplicates in a collection of content items
        /// </summary>
        public async Task<int> FindDuplicatesAsync(List<ContentItem> items)
        {
            int duplicateCount = 0;

            foreach (var item in items)
            {
                // Generate content fingerprint
                item.ContentHash = GenerateFingerprint(item);

                // Check for exact hash match
                if (_contentHashes.TryGetValue(item.ContentHash, out var existing))
                {
                    item.IsDuplicate = true;
                    item.DuplicateOf = existing.Id;
                    duplicateCount++;
                    continue;
                }

                // Check for fuzzy title match
                var normalizedTitle = NormalizeTitle(item.Title);
                if (_titleIndex.TryGetValue(normalizedTitle, out var titleMatches))
                {
                    // Check if same author
                    var sameAuthor = titleMatches.FirstOrDefault(m => 
                        NormalizeAuthor(m.Author) == NormalizeAuthor(item.Author));
                    
                    if (sameAuthor != null)
                    {
                        item.IsDuplicate = true;
                        item.DuplicateOf = sameAuthor.Id;
                        duplicateCount++;
                        continue;
                    }
                    
                    titleMatches.Add(item);
                }
                else
                {
                    _titleIndex[normalizedTitle] = new List<ContentItem> { item };
                }

                _contentHashes[item.ContentHash] = item;
            }

            return duplicateCount;
        }

        public List<ContentItem> GetUniqueItems(List<ContentItem> items)
        {
            return items.Where(i => !i.IsDuplicate).ToList();
        }

        private string GenerateFingerprint(ContentItem item)
        {
            var data = $"{NormalizeTitle(item.Title)}|{NormalizeAuthor(item.Author)}|{item.FirstPublishYear}";
            using var sha256 = SHA256.Create();
            var hash = sha256.ComputeHash(Encoding.UTF8.GetBytes(data));
            return Convert.ToBase64String(hash);
        }

        private string NormalizeTitle(string title)
        {
            if (string.IsNullOrEmpty(title)) return "";
            
            // Remove common prefixes and suffixes
            title = Regex.Replace(title, @"^(the|a|an)\s+", "", RegexOptions.IgnoreCase);
            title = Regex.Replace(title, @"\s*[\(\[].*?[\)\]]\s*$", "");
            
            // Normalize whitespace and case
            title = Regex.Replace(title.ToLower().Trim(), @"\s+", " ");
            
            // Remove punctuation
            title = Regex.Replace(title, @"[^\w\s]", "");
            
            return title;
        }

        private string NormalizeAuthor(string author)
        {
            if (string.IsNullOrEmpty(author)) return "";
            
            // Normalize case and whitespace
            author = Regex.Replace(author.ToLower().Trim(), @"\s+", " ");
            
            // Remove titles and suffixes
            author = Regex.Replace(author, @"\b(dr|mr|mrs|ms|jr|sr|iii|ii|iv)\b\.?", "", RegexOptions.IgnoreCase);
            
            return author.Trim();
        }
    }

    /// <summary>
    /// Metadata enrichment from multiple sources
    /// </summary>
    public class MetadataEnricher
    {
        /// <summary>
        /// Enrich content item with additional metadata from various sources
        /// </summary>
        public async Task EnrichAsync(ContentItem item)
        {
            // Try to find true name if title looks like it needs cleaning
            if (NeedsNameCleaning(item.Title))
            {
                item.TrueName = CleanAndNormalizeName(item.Title);
            }
            else
            {
                item.TrueName = item.Title;
            }

            // Detect series information
            DetectSeries(item);

            // Normalize subjects
            item.Subjects = NormalizeSubjects(item.Subjects);
        }

        private bool NeedsNameCleaning(string title)
        {
            var indicators = new[] { 
                "Project Gutenberg", 
                "eBook", 
                "EBook",
                "edition",
                "vol.",
                "volume"
            };
            
            return indicators.Any(i => title.Contains(i, StringComparison.OrdinalIgnoreCase));
        }

        private string CleanAndNormalizeName(string title)
        {
            // Remove Project Gutenberg prefixes
            var cleaned = Regex.Replace(title, @"^.*?(?:eBook|EBook)\s+(?:of\s+)?", "", RegexOptions.IgnoreCase);
            
            // Remove trailing metadata in parentheses
            cleaned = Regex.Replace(cleaned, @"\s*\([^)]+\)\s*$", "");
            
            // Remove "by Author Name" if present at end
            cleaned = Regex.Replace(cleaned, @",?\s+by\s+[^,]+$", "", RegexOptions.IgnoreCase);
            
            return cleaned.Trim();
        }

        private void DetectSeries(ContentItem item)
        {
            // Common series patterns
            var patterns = new[]
            {
                @"(.+?)\s*[\(\[]?\s*(?:Book|Vol\.?|Volume|Part|#)\s*(\d+)\s*[\)\]]?",
                @"(.+?)\s*[\(\[]?\s*(\d+)\s*(?:of|in|/)\s*\d+\s*[\)\]]?",
                @"^(.+?)\s+(\d+):\s*(.+)$"
            };

            foreach (var pattern in patterns)
            {
                var match = Regex.Match(item.Title, pattern, RegexOptions.IgnoreCase);
                if (match.Success)
                {
                    item.Series = match.Groups[1].Value.Trim();
                    if (int.TryParse(match.Groups[2].Value, out var num))
                    {
                        item.SeriesNumber = num;
                    }
                    break;
                }
            }
        }

        private List<string> NormalizeSubjects(List<string> subjects)
        {
            return subjects
                .Select(s => s.Trim())
                .Where(s => !string.IsNullOrEmpty(s))
                .Select(s => char.ToUpper(s[0]) + s.Substring(1).ToLower())
                .Distinct()
                .ToList();
        }
    }
}
