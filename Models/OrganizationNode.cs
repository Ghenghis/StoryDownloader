using System.Collections.ObjectModel;

namespace StoryDownloader.Models
{
    public class OrganizationNode
    {
        public string Name { get; set; } = string.Empty;
        public string Icon { get; set; } = "[DIR]";
        public string Info { get; set; } = string.Empty;
        public string FullPath { get; set; } = string.Empty;
        public bool IsDirectory { get; set; } = true;
        public long SizeBytes { get; set; }
        public int FileCount { get; set; }
        public ObservableCollection<OrganizationNode> Children { get; set; } = new();

        public OrganizationNode()
        {
        }

        public OrganizationNode(string name, string icon = "[DIR]", string info = "")
        {
            Name = name;
            Icon = icon;
            Info = info;
        }

        public override string ToString()
        {
            return $"{Icon} {Name} {Info}".Trim();
        }
    }
}
