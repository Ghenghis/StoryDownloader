using System.Windows;
using StoryDownloader.ViewModels;

namespace StoryDownloader
{
    public partial class MainWindow : Window
    {
        public MainWindow(MainViewModel viewModel)
        {
            InitializeComponent();
            DataContext = viewModel;
        }
    }
}
