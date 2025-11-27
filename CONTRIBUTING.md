<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=100&section=header&text=Contributing%20Guide&fontSize=30&fontColor=fff&animation=twinkling"/>

# Contributing to StoryDownloader

**Thank you for your interest in contributing!** 🎉

Every contribution helps preserve Native American stories for future generations.

</div>

---

## 📋 Table of Contents

- [Code of Conduct](#-code-of-conduct)
- [Getting Started](#-getting-started)
- [Development Setup](#-development-setup)
- [Making Changes](#-making-changes)
- [Commit Guidelines](#-commit-guidelines)
- [Pull Request Process](#-pull-request-process)
- [Code Style](#-code-style)
- [Testing](#-testing)
- [Documentation](#-documentation)

---

## 📜 Code of Conduct

By participating in this project, you agree to maintain a **respectful and inclusive environment**.

### Our Standards

✅ **Do:**
- Use welcoming and inclusive language
- Be respectful of differing viewpoints
- Accept constructive criticism gracefully
- Focus on what's best for the community
- Show empathy towards others

❌ **Don't:**
- Use trolling, insulting, or derogatory comments
- Engage in personal or political attacks
- Harass others publicly or privately
- Publish others' private information

---

## 🚀 Getting Started

### Prerequisites

| Requirement | Version | Purpose |
|-------------|---------|---------|
| Python | 3.10+ | Core runtime |
| Git | Latest | Version control |
| FFmpeg | Latest | Video processing |
| NVIDIA GPU | Optional | Accelerated rendering |

### Types of Contributions

<table>
<tr>
<td align="center" width="25%">

### 🐛
**Bug Fixes**

Found a bug? Fix it!

</td>
<td align="center" width="25%">

### ✨
**Features**

Add new functionality

</td>
<td align="center" width="25%">

### 📖
**Documentation**

Improve our docs

</td>
<td align="center" width="25%">

### 🧪
**Tests**

Increase coverage

</td>
</tr>
</table>

---

## 💻 Development Setup

### 1. Fork & Clone

```bash
# Fork via GitHub UI, then:
git clone https://github.com/YOUR_USERNAME/StoryDownloader.git
cd StoryDownloader

# Add upstream remote
git remote add upstream https://github.com/Ghenghis/StoryDownloader.git
```

### 2. Create Virtual Environment

```bash
# Create venv
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate
```

### 3. Install Dependencies

```bash
# Production dependencies
pip install -r Engine/requirements.txt

# Development dependencies
pip install -r requirements-dev.txt

# Pre-commit hooks
pip install pre-commit
pre-commit install
```

### 4. Configure Environment

```bash
# Copy example config (NEVER commit real keys!)
cp .env.local.example .env.local

# Edit with your test API keys
notepad .env.local    # Windows
nano .env.local       # Linux/Mac
```

### 5. Verify Setup

```bash
# Run tests
pytest tests/ -v

# Check linting
ruff check .

# Verify syntax
python -m py_compile Engine/*.py
```

---

## 🔧 Making Changes

### Branch Naming Convention

```
┌─────────────────────────────────────────────────────────────┐
│  Branch Type    │  Pattern              │  Example          │
├─────────────────┼───────────────────────┼───────────────────┤
│  Feature        │  feature/description  │  feature/add-tts  │
│  Bug Fix        │  bugfix/description   │  bugfix/fix-upload│
│  Hotfix         │  hotfix/description   │  hotfix/security  │
│  Documentation  │  docs/description     │  docs/api-guide   │
│  Refactor       │  refactor/description │  refactor/engine  │
│  Test           │  test/description     │  test/coverage    │
└─────────────────┴───────────────────────┴───────────────────┘
```

### Workflow

```bash
# 1. Sync with upstream
git fetch upstream
git checkout main
git merge upstream/main

# 2. Create feature branch
git checkout -b feature/your-feature-name

# 3. Make changes
# ... edit files ...

# 4. Stage and commit
git add .
git commit -m "feat: add your feature description"

# 5. Push to your fork
git push origin feature/your-feature-name

# 6. Open PR via GitHub UI
```

---

## 📝 Commit Guidelines

We use **[Conventional Commits](https://www.conventionalcommits.org/)** for clear history.

### Format

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### Types

| Type | Description | Example |
|------|-------------|---------|
| `feat` | New feature | `feat(video): add batch rendering` |
| `fix` | Bug fix | `fix(upload): resolve timeout issue` |
| `docs` | Documentation | `docs(readme): update installation` |
| `style` | Formatting | `style: fix indentation` |
| `refactor` | Code restructure | `refactor(engine): optimize search` |
| `test` | Add tests | `test(api): add unit tests` |
| `chore` | Maintenance | `chore: update dependencies` |
| `perf` | Performance | `perf(render): improve GPU usage` |

### Examples

```bash
# Feature
git commit -m "feat(scheduler): add optimal time calculation"

# Bug fix with issue reference
git commit -m "fix(dashboard): resolve progress bar overflow

Fixes #123"

# Breaking change
git commit -m "feat(api)!: change video creation response format

BREAKING CHANGE: Response now includes metadata object"
```

---

## 🔄 Pull Request Process

### Before Submitting

- [ ] Code follows style guidelines
- [ ] Tests pass locally (`pytest tests/ -v`)
- [ ] Linting passes (`ruff check .`)
- [ ] Documentation updated (if needed)
- [ ] Commit messages follow convention
- [ ] Branch is up-to-date with main

### PR Template

When you open a PR, fill out the template:

1. **Title:** Clear, descriptive (e.g., "feat: add batch video queue")
2. **Description:** What and why
3. **Issue Link:** `Fixes #123`
4. **Type:** Bug fix / Feature / etc.
5. **Testing:** How you tested
6. **Screenshots:** For UI changes

### Review Process

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Open PR    │ ──► │  CI Checks   │ ──► │ Code Review  │ ──► │    Merge     │
│              │     │  (Auto)      │     │  (Manual)    │     │              │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
```

1. **Automated checks** run (CI/CD)
2. **Maintainer reviews** code
3. **Address feedback** if needed
4. **Approval** and merge

---

## 🎨 Code Style

### Python Style

We follow **PEP 8** with these tools:

```bash
# Format code
black .

# Sort imports
isort .

# Lint
ruff check .

# Type check (optional)
mypy Engine/
```

### Key Guidelines

```python
# ✅ Good: Type hints
def create_video(topic: str, duration: int = 5) -> Path:
    """Create a video from the given topic.
    
    Args:
        topic: The story topic to create video for
        duration: Video duration in minutes
        
    Returns:
        Path to the created video file
    """
    pass

# ✅ Good: Descriptive names
class VideoProductionPipeline:
    def __init__(self, config: PipelineConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)

# ✅ Good: Error handling
try:
    result = await api.generate_image(prompt)
except APIError as e:
    logger.error(f"Image generation failed: {e}")
    raise VideoCreationError(f"Failed to generate image: {e}") from e
```

### File Organization

```python
# Standard library imports
import asyncio
import logging
from pathlib import Path

# Third-party imports
import aiohttp
from openai import OpenAI

# Local imports
from .config import Config
from .utils import sanitize_filename
```

---

## 🧪 Testing

### Running Tests

```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=Engine --cov-report=html

# Specific file
pytest tests/test_engine.py -v

# Specific test
pytest tests/test_engine.py::test_search -v

# Parallel execution
pytest tests/ -n auto
```

### Writing Tests

```python
# tests/test_video_creator.py
import pytest
from Engine.youtube_story_creator import YouTubeStoryPipeline


class TestVideoCreator:
    """Tests for video creation pipeline."""
    
    @pytest.fixture
    def pipeline(self):
        """Create a test pipeline instance."""
        return YouTubeStoryPipeline()
    
    def test_script_generation(self, pipeline):
        """Test that scripts are generated correctly."""
        script = pipeline.generate_script("Test Topic")
        
        assert script is not None
        assert len(script) > 100
        assert "Test Topic" in script or "test topic" in script.lower()
    
    @pytest.mark.asyncio
    async def test_video_creation(self, pipeline):
        """Test full video creation pipeline."""
        result = await pipeline.create_story_video(
            topic="Test Story",
            duration_minutes=1
        )
        
        assert result is not None
        assert result.exists()
```

### Test Categories

| Category | Location | Purpose |
|----------|----------|---------|
| Unit | `tests/test_*.py` | Individual functions |
| Integration | `tests/integration/` | Component interaction |
| E2E | `tests/e2e/` | Full pipeline |

---

## 📖 Documentation

### Docstring Style

We use **Google-style docstrings**:

```python
def process_video(
    input_path: Path,
    output_path: Path,
    codec: str = "h264_nvenc"
) -> bool:
    """Process a video file with the specified codec.
    
    Takes an input video and re-encodes it using the specified
    codec, with GPU acceleration if available.
    
    Args:
        input_path: Path to the input video file.
        output_path: Path where the output will be saved.
        codec: Video codec to use. Defaults to "h264_nvenc" for
            NVIDIA GPU acceleration.
    
    Returns:
        True if processing succeeded, False otherwise.
    
    Raises:
        FileNotFoundError: If input_path doesn't exist.
        VideoProcessingError: If encoding fails.
    
    Example:
        >>> process_video(Path("input.mp4"), Path("output.mp4"))
        True
    """
```

### README Updates

When adding features, update:
- Feature list in README.md
- Usage examples
- Configuration options
- API documentation

---

## 🎯 Native American Content Guidelines

When contributing content-related features:

### Respect & Accuracy

- ✅ Use respectful terminology
- ✅ Verify historical accuracy
- ✅ Credit tribal nations appropriately
- ✅ Acknowledge sacred/sensitive content

### Topic Suggestions

When adding default topics, consider:
- Historical figures and events
- Traditional legends and folklore
- Cultural achievements
- Modern contributions

---

## 🆘 Getting Help

<table>
<tr>
<td align="center">

### 💬 Discussions

General questions

[![Discussions](https://img.shields.io/badge/GitHub-Discussions-blue?style=flat-square&logo=github)](../../discussions)

</td>
<td align="center">

### 🐛 Issues

Bug reports

[![Issues](https://img.shields.io/badge/GitHub-Issues-red?style=flat-square&logo=github)](../../issues)

</td>
<td align="center">

### 📧 Email

Private inquiries

[![Email](https://img.shields.io/badge/Contact-Email-green?style=flat-square&logo=gmail)](mailto:)

</td>
</tr>
</table>

---

<div align="center">

## 🙏 Thank You!

Every contribution, no matter how small, helps preserve these important stories.

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=100&section=footer&animation=twinkling"/>

**Happy Contributing!** 🎉

</div>
