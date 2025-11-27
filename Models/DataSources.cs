using System.Collections.Generic;

namespace StoryDownloader.Models
{
    /// <summary>
    /// Comprehensive data source definitions for enterprise content acquisition.
    /// Supports 56+ file types across multiple categories.
    /// </summary>
    public static class DataSources
    {
        // ============================================================
        // PRIMARY CONTENT SOURCES - Archives & Libraries
        // ============================================================
        public static readonly SourceDefinition InternetArchive = new()
        {
            Id = "internet_archive",
            Name = "Internet Archive",
            BaseUrl = "https://archive.org",
            ApiUrl = "https://archive.org/advancedsearch.php",
            Category = SourceCategory.Archive,
            SupportedFormats = new[] { "PDF", "EPUB", "TXT", "MP3", "MP4", "WAV", "FLAC", "OGG", "DJVU", "MOBI", "AZW3" },
            RateLimit = 100,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition ProjectGutenberg = new()
        {
            Id = "project_gutenberg",
            Name = "Project Gutenberg",
            BaseUrl = "https://www.gutenberg.org",
            ApiUrl = "https://www.gutenberg.org/ebooks/search/",
            Category = SourceCategory.Library,
            SupportedFormats = new[] { "TXT", "HTML", "EPUB", "MOBI", "PDF" },
            RateLimit = 50,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition OpenLibrary = new()
        {
            Id = "open_library",
            Name = "Open Library",
            BaseUrl = "https://openlibrary.org",
            ApiUrl = "https://openlibrary.org/search.json",
            Category = SourceCategory.Library,
            SupportedFormats = new[] { "PDF", "EPUB", "TXT", "DJVU" },
            RateLimit = 100,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition LibriVox = new()
        {
            Id = "librivox",
            Name = "LibriVox",
            BaseUrl = "https://librivox.org",
            ApiUrl = "https://librivox.org/api/feed/audiobooks",
            Category = SourceCategory.Audiobook,
            SupportedFormats = new[] { "MP3", "OGG", "M4B", "FLAC" },
            RateLimit = 50,
            RequiresAuth = false,
            IsEnabled = true
        };

        // ============================================================
        // AI/ML SOURCES - Datasets & Models
        // ============================================================
        public static readonly SourceDefinition HuggingFace = new()
        {
            Id = "huggingface",
            Name = "HuggingFace",
            BaseUrl = "https://huggingface.co",
            ApiUrl = "https://huggingface.co/api/datasets",
            Category = SourceCategory.Dataset,
            SupportedFormats = new[] { "JSON", "JSONL", "CSV", "PARQUET", "TXT", "ZIP", "TAR", "GZ" },
            RateLimit = 100,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition Kaggle = new()
        {
            Id = "kaggle",
            Name = "Kaggle Datasets",
            BaseUrl = "https://www.kaggle.com",
            ApiUrl = "https://www.kaggle.com/api/v1/datasets/list",
            Category = SourceCategory.Dataset,
            SupportedFormats = new[] { "CSV", "JSON", "ZIP", "PARQUET", "TXT", "XLSX" },
            RateLimit = 50,
            RequiresAuth = true,
            IsEnabled = true
        };

        public static readonly SourceDefinition CommonCrawl = new()
        {
            Id = "common_crawl",
            Name = "Common Crawl",
            BaseUrl = "https://commoncrawl.org",
            ApiUrl = "https://index.commoncrawl.org",
            Category = SourceCategory.Dataset,
            SupportedFormats = new[] { "WARC", "WET", "WAT", "GZ" },
            RateLimit = 20,
            RequiresAuth = false,
            IsEnabled = true
        };

        // ============================================================
        // CODE & DOCUMENTATION SOURCES
        // ============================================================
        public static readonly SourceDefinition GitHub = new()
        {
            Id = "github",
            Name = "GitHub",
            BaseUrl = "https://github.com",
            ApiUrl = "https://api.github.com/search/repositories",
            Category = SourceCategory.Code,
            SupportedFormats = new[] { "MD", "TXT", "JSON", "YAML", "XML", "RST", "ADOC", "ZIP", "TAR" },
            RateLimit = 60,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition GitLab = new()
        {
            Id = "gitlab",
            Name = "GitLab",
            BaseUrl = "https://gitlab.com",
            ApiUrl = "https://gitlab.com/api/v4/projects",
            Category = SourceCategory.Code,
            SupportedFormats = new[] { "MD", "TXT", "JSON", "YAML", "XML", "RST", "ZIP" },
            RateLimit = 60,
            RequiresAuth = false,
            IsEnabled = true
        };

        // ============================================================
        // ACADEMIC & RESEARCH SOURCES
        // ============================================================
        public static readonly SourceDefinition ArXiv = new()
        {
            Id = "arxiv",
            Name = "arXiv",
            BaseUrl = "https://arxiv.org",
            ApiUrl = "http://export.arxiv.org/api/query",
            Category = SourceCategory.Academic,
            SupportedFormats = new[] { "PDF", "PS", "TEX", "HTML" },
            RateLimit = 30,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition SemanticScholar = new()
        {
            Id = "semantic_scholar",
            Name = "Semantic Scholar",
            BaseUrl = "https://www.semanticscholar.org",
            ApiUrl = "https://api.semanticscholar.org/graph/v1/paper/search",
            Category = SourceCategory.Academic,
            SupportedFormats = new[] { "PDF", "JSON" },
            RateLimit = 100,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition CORE = new()
        {
            Id = "core",
            Name = "CORE Research",
            BaseUrl = "https://core.ac.uk",
            ApiUrl = "https://api.core.ac.uk/v3/search/works",
            Category = SourceCategory.Academic,
            SupportedFormats = new[] { "PDF", "TXT" },
            RateLimit = 50,
            RequiresAuth = true,
            IsEnabled = true
        };

        public static readonly SourceDefinition PubMed = new()
        {
            Id = "pubmed",
            Name = "PubMed Central",
            BaseUrl = "https://www.ncbi.nlm.nih.gov/pmc",
            ApiUrl = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
            Category = SourceCategory.Academic,
            SupportedFormats = new[] { "PDF", "XML", "TXT" },
            RateLimit = 30,
            RequiresAuth = false,
            IsEnabled = true
        };

        // ============================================================
        // MEDIA SOURCES - Audio/Video
        // ============================================================
        public static readonly SourceDefinition FreeMusicArchive = new()
        {
            Id = "free_music_archive",
            Name = "Free Music Archive",
            BaseUrl = "https://freemusicarchive.org",
            ApiUrl = "https://freemusicarchive.org/api/get",
            Category = SourceCategory.Audio,
            SupportedFormats = new[] { "MP3", "WAV", "FLAC", "OGG" },
            RateLimit = 50,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition Jamendo = new()
        {
            Id = "jamendo",
            Name = "Jamendo",
            BaseUrl = "https://www.jamendo.com",
            ApiUrl = "https://api.jamendo.com/v3.0",
            Category = SourceCategory.Audio,
            SupportedFormats = new[] { "MP3", "OGG", "FLAC" },
            RateLimit = 100,
            RequiresAuth = true,
            IsEnabled = true
        };

        // ============================================================
        // GOVERNMENT & PUBLIC DATA
        // ============================================================
        public static readonly SourceDefinition DataGov = new()
        {
            Id = "data_gov",
            Name = "Data.gov",
            BaseUrl = "https://data.gov",
            ApiUrl = "https://catalog.data.gov/api/3/action/package_search",
            Category = SourceCategory.Government,
            SupportedFormats = new[] { "CSV", "JSON", "XML", "PDF", "XLS", "XLSX", "ZIP" },
            RateLimit = 100,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition LOC = new()
        {
            Id = "loc",
            Name = "Library of Congress",
            BaseUrl = "https://www.loc.gov",
            ApiUrl = "https://www.loc.gov/search/",
            Category = SourceCategory.Government,
            SupportedFormats = new[] { "PDF", "TXT", "XML", "JSON", "JPEG", "TIFF", "MP3", "MP4" },
            RateLimit = 50,
            RequiresAuth = false,
            IsEnabled = true
        };

        // ============================================================
        // SPECIALIZED STORY/BOOK SOURCES
        // ============================================================
        public static readonly SourceDefinition StandardEbooks = new()
        {
            Id = "standard_ebooks",
            Name = "Standard Ebooks",
            BaseUrl = "https://standardebooks.org",
            ApiUrl = "https://standardebooks.org/opds",
            Category = SourceCategory.Library,
            SupportedFormats = new[] { "EPUB", "EPUB3", "AZW3", "KEPUB" },
            RateLimit = 50,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition FadedPage = new()
        {
            Id = "faded_page",
            Name = "Faded Page",
            BaseUrl = "https://www.fadedpage.com",
            ApiUrl = "https://www.fadedpage.com/search.php",
            Category = SourceCategory.Library,
            SupportedFormats = new[] { "EPUB", "PDF", "HTML", "TXT" },
            RateLimit = 30,
            RequiresAuth = false,
            IsEnabled = true
        };

        public static readonly SourceDefinition ManyBooks = new()
        {
            Id = "manybooks",
            Name = "ManyBooks",
            BaseUrl = "https://manybooks.net",
            ApiUrl = "https://manybooks.net/search-book",
            Category = SourceCategory.Library,
            SupportedFormats = new[] { "EPUB", "MOBI", "PDF", "TXT", "HTML" },
            RateLimit = 30,
            RequiresAuth = false,
            IsEnabled = true
        };

        // ============================================================
        // ALL SOURCES COLLECTION
        // ============================================================
        public static readonly List<SourceDefinition> AllSources = new()
        {
            // Archives & Libraries
            InternetArchive,
            ProjectGutenberg,
            OpenLibrary,
            LibriVox,
            StandardEbooks,
            FadedPage,
            ManyBooks,
            
            // AI/ML Sources
            HuggingFace,
            Kaggle,
            CommonCrawl,
            
            // Code & Documentation
            GitHub,
            GitLab,
            
            // Academic & Research
            ArXiv,
            SemanticScholar,
            CORE,
            PubMed,
            
            // Media Sources
            FreeMusicArchive,
            Jamendo,
            
            // Government & Public Data
            DataGov,
            LOC
        };

        // ============================================================
        // SUPPORTED FILE TYPES - 56+ Types
        // ============================================================
        public static readonly Dictionary<string, FileTypeDefinition> SupportedFileTypes = new()
        {
            // Text Documents
            { "TXT", new FileTypeDefinition("TXT", "Plain Text", FileCategory.Text) },
            { "MD", new FileTypeDefinition("MD", "Markdown", FileCategory.Text) },
            { "RST", new FileTypeDefinition("RST", "reStructuredText", FileCategory.Text) },
            { "ADOC", new FileTypeDefinition("ADOC", "AsciiDoc", FileCategory.Text) },
            { "HTML", new FileTypeDefinition("HTML", "HTML Document", FileCategory.Text) },
            { "XML", new FileTypeDefinition("XML", "XML Document", FileCategory.Text) },
            { "JSON", new FileTypeDefinition("JSON", "JSON Data", FileCategory.Text) },
            { "JSONL", new FileTypeDefinition("JSONL", "JSON Lines", FileCategory.Text) },
            { "YAML", new FileTypeDefinition("YAML", "YAML Document", FileCategory.Text) },
            { "CSV", new FileTypeDefinition("CSV", "Comma-Separated Values", FileCategory.Text) },
            { "TSV", new FileTypeDefinition("TSV", "Tab-Separated Values", FileCategory.Text) },
            
            // Ebooks
            { "EPUB", new FileTypeDefinition("EPUB", "EPUB Ebook", FileCategory.Ebook) },
            { "EPUB3", new FileTypeDefinition("EPUB3", "EPUB 3 Ebook", FileCategory.Ebook) },
            { "MOBI", new FileTypeDefinition("MOBI", "Kindle MOBI", FileCategory.Ebook) },
            { "AZW", new FileTypeDefinition("AZW", "Kindle AZW", FileCategory.Ebook) },
            { "AZW3", new FileTypeDefinition("AZW3", "Kindle AZW3", FileCategory.Ebook) },
            { "KFX", new FileTypeDefinition("KFX", "Kindle KFX", FileCategory.Ebook) },
            { "KEPUB", new FileTypeDefinition("KEPUB", "Kobo EPUB", FileCategory.Ebook) },
            { "FB2", new FileTypeDefinition("FB2", "FictionBook", FileCategory.Ebook) },
            { "LIT", new FileTypeDefinition("LIT", "Microsoft LIT", FileCategory.Ebook) },
            { "PDB", new FileTypeDefinition("PDB", "Palm Database", FileCategory.Ebook) },
            { "LRF", new FileTypeDefinition("LRF", "Sony LRF", FileCategory.Ebook) },
            
            // Documents
            { "PDF", new FileTypeDefinition("PDF", "PDF Document", FileCategory.Document) },
            { "DOC", new FileTypeDefinition("DOC", "Word Document", FileCategory.Document) },
            { "DOCX", new FileTypeDefinition("DOCX", "Word Document (OOXML)", FileCategory.Document) },
            { "ODT", new FileTypeDefinition("ODT", "OpenDocument Text", FileCategory.Document) },
            { "RTF", new FileTypeDefinition("RTF", "Rich Text Format", FileCategory.Document) },
            { "TEX", new FileTypeDefinition("TEX", "LaTeX Document", FileCategory.Document) },
            { "DJVU", new FileTypeDefinition("DJVU", "DjVu Document", FileCategory.Document) },
            { "XPS", new FileTypeDefinition("XPS", "XPS Document", FileCategory.Document) },
            { "PS", new FileTypeDefinition("PS", "PostScript", FileCategory.Document) },
            
            // Audio
            { "MP3", new FileTypeDefinition("MP3", "MP3 Audio", FileCategory.Audio) },
            { "WAV", new FileTypeDefinition("WAV", "WAV Audio", FileCategory.Audio) },
            { "FLAC", new FileTypeDefinition("FLAC", "FLAC Audio", FileCategory.Audio) },
            { "OGG", new FileTypeDefinition("OGG", "OGG Vorbis Audio", FileCategory.Audio) },
            { "M4A", new FileTypeDefinition("M4A", "M4A Audio", FileCategory.Audio) },
            { "M4B", new FileTypeDefinition("M4B", "M4B Audiobook", FileCategory.Audio) },
            { "AAC", new FileTypeDefinition("AAC", "AAC Audio", FileCategory.Audio) },
            { "WMA", new FileTypeDefinition("WMA", "Windows Media Audio", FileCategory.Audio) },
            { "AIFF", new FileTypeDefinition("AIFF", "AIFF Audio", FileCategory.Audio) },
            { "APE", new FileTypeDefinition("APE", "Monkey's Audio", FileCategory.Audio) },
            
            // Video
            { "MP4", new FileTypeDefinition("MP4", "MP4 Video", FileCategory.Video) },
            { "MKV", new FileTypeDefinition("MKV", "Matroska Video", FileCategory.Video) },
            { "AVI", new FileTypeDefinition("AVI", "AVI Video", FileCategory.Video) },
            { "MOV", new FileTypeDefinition("MOV", "QuickTime Video", FileCategory.Video) },
            { "WMV", new FileTypeDefinition("WMV", "Windows Media Video", FileCategory.Video) },
            { "FLV", new FileTypeDefinition("FLV", "Flash Video", FileCategory.Video) },
            { "WEBM", new FileTypeDefinition("WEBM", "WebM Video", FileCategory.Video) },
            
            // Images
            { "JPEG", new FileTypeDefinition("JPEG", "JPEG Image", FileCategory.Image) },
            { "JPG", new FileTypeDefinition("JPG", "JPEG Image", FileCategory.Image) },
            { "PNG", new FileTypeDefinition("PNG", "PNG Image", FileCategory.Image) },
            { "GIF", new FileTypeDefinition("GIF", "GIF Image", FileCategory.Image) },
            { "TIFF", new FileTypeDefinition("TIFF", "TIFF Image", FileCategory.Image) },
            { "BMP", new FileTypeDefinition("BMP", "Bitmap Image", FileCategory.Image) },
            { "SVG", new FileTypeDefinition("SVG", "SVG Vector", FileCategory.Image) },
            { "WEBP", new FileTypeDefinition("WEBP", "WebP Image", FileCategory.Image) },
            
            // Archives
            { "ZIP", new FileTypeDefinition("ZIP", "ZIP Archive", FileCategory.Archive) },
            { "RAR", new FileTypeDefinition("RAR", "RAR Archive", FileCategory.Archive) },
            { "7Z", new FileTypeDefinition("7Z", "7-Zip Archive", FileCategory.Archive) },
            { "TAR", new FileTypeDefinition("TAR", "TAR Archive", FileCategory.Archive) },
            { "GZ", new FileTypeDefinition("GZ", "GZIP Archive", FileCategory.Archive) },
            { "BZ2", new FileTypeDefinition("BZ2", "BZIP2 Archive", FileCategory.Archive) },
            { "XZ", new FileTypeDefinition("XZ", "XZ Archive", FileCategory.Archive) },
            
            // Data/Database
            { "PARQUET", new FileTypeDefinition("PARQUET", "Apache Parquet", FileCategory.Data) },
            { "SQLITE", new FileTypeDefinition("SQLITE", "SQLite Database", FileCategory.Data) },
            { "XLS", new FileTypeDefinition("XLS", "Excel Spreadsheet", FileCategory.Data) },
            { "XLSX", new FileTypeDefinition("XLSX", "Excel Spreadsheet (OOXML)", FileCategory.Data) },
            { "ODS", new FileTypeDefinition("ODS", "OpenDocument Spreadsheet", FileCategory.Data) },
            
            // Web Archives
            { "WARC", new FileTypeDefinition("WARC", "Web Archive", FileCategory.Archive) },
            { "WET", new FileTypeDefinition("WET", "WARC Extracted Text", FileCategory.Archive) },
            { "WAT", new FileTypeDefinition("WAT", "WARC Metadata", FileCategory.Archive) }
        };
    }

    public class SourceDefinition
    {
        public string Id { get; set; } = string.Empty;
        public string Name { get; set; } = string.Empty;
        public string BaseUrl { get; set; } = string.Empty;
        public string ApiUrl { get; set; } = string.Empty;
        public SourceCategory Category { get; set; }
        public string[] SupportedFormats { get; set; } = System.Array.Empty<string>();
        public int RateLimit { get; set; } // requests per minute
        public bool RequiresAuth { get; set; }
        public bool IsEnabled { get; set; }
    }

    public class FileTypeDefinition
    {
        public string Extension { get; set; }
        public string Description { get; set; }
        public FileCategory Category { get; set; }

        public FileTypeDefinition(string extension, string description, FileCategory category)
        {
            Extension = extension;
            Description = description;
            Category = category;
        }
    }

    public enum SourceCategory
    {
        Archive,
        Library,
        Audiobook,
        Dataset,
        Code,
        Academic,
        Audio,
        Video,
        Government,
        Image
    }

    public enum FileCategory
    {
        Text,
        Ebook,
        Document,
        Audio,
        Video,
        Image,
        Archive,
        Data
    }
}
