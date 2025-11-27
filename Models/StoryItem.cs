using System;
using System.ComponentModel;
using System.Runtime.CompilerServices;

namespace StoryDownloader.Models
{
    public class StoryItem : INotifyPropertyChanged
    {
        private bool _isSelected;
        private bool _isDownloading;
        private bool _isDownloaded;
        private double _downloadProgress;

        public string Title { get; set; } = string.Empty;
        public string Author { get; set; } = string.Empty;
        public string Source { get; set; } = string.Empty;
        public string Format { get; set; } = string.Empty;
        public string Size { get; set; } = string.Empty;
        public string DownloadUrl { get; set; } = string.Empty;
        public string Topic { get; set; } = string.Empty;
        public string Description { get; set; } = string.Empty;
        public int WordCount { get; set; }
        public int ChapterCount { get; set; }
        public string Duration { get; set; } = string.Empty; // For audio/video
        public string Quality { get; set; } = string.Empty; // For audio/video
        public DateTime CreatedAt { get; set; } = DateTime.Now;
        public string[] Tags { get; set; } = Array.Empty<string>();

        public bool IsSelected
        {
            get => _isSelected;
            set => SetProperty(ref _isSelected, value);
        }

        public bool IsDownloading
        {
            get => _isDownloading;
            set => SetProperty(ref _isDownloading, value);
        }

        public bool IsDownloaded
        {
            get => _isDownloaded;
            set => SetProperty(ref _isDownloaded, value);
        }

        public double DownloadProgress
        {
            get => _downloadProgress;
            set => SetProperty(ref _downloadProgress, value);
        }

        public event PropertyChangedEventHandler? PropertyChanged;

        protected virtual void OnPropertyChanged([CallerMemberName] string? propertyName = null)
        {
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(propertyName));
        }

        protected bool SetProperty<T>(ref T field, T value, [CallerMemberName] string? propertyName = null)
        {
            if (Equals(field, value)) return false;
            field = value;
            OnPropertyChanged(propertyName);
            return true;
        }

        public override string ToString()
        {
            return $"{Title} - {Author} ({Format})";
        }
    }
}
