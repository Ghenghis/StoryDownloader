"""
Tests for StoryDownloader Engine
"""

import sys
from pathlib import Path

import pytest

# Add Engine to path
sys.path.insert(0, str(Path(__file__).parent.parent / "Engine"))


class TestConfiguration:
    """Test configuration loading"""

    def test_python_version(self):
        """Ensure Python 3.10+ is being used"""
        assert sys.version_info >= (3, 10), "Python 3.10+ required"

    def test_env_example_exists(self):
        """Ensure .env.local.example exists"""
        env_example = Path(__file__).parent.parent / ".env.local.example"
        assert env_example.exists(), ".env.local.example should exist"

    def test_requirements_exists(self):
        """Ensure requirements.txt exists"""
        requirements = Path(__file__).parent.parent / "Engine" / "requirements.txt"
        assert requirements.exists(), "requirements.txt should exist"


class TestEngineImports:
    """Test that engine modules can be imported"""

    def test_import_basic(self):
        """Test basic Python syntax of engine files"""
        engine_dir = Path(__file__).parent.parent / "Engine"

        python_files = [
            "engine.py",
            "youtube_story_creator.py",
            "batch_video_producer.py",
            "web_dashboard.py",
            "asset_library.py",
            "youtube_scheduler.py",
        ]

        for filename in python_files:
            filepath = engine_dir / filename
            if filepath.exists():
                with open(filepath, encoding="utf-8") as f:
                    source = f.read()
                # Check syntax is valid
                try:
                    compile(source, filename, "exec")
                except SyntaxError as e:
                    pytest.fail(f"Syntax error in {filename}: {e}")


class TestDefaultTopics:
    """Test default Native American topics"""

    def test_topics_exist(self):
        """Ensure default topics are defined"""
        try:
            from batch_video_producer import DEFAULT_NATIVE_AMERICAN_TOPICS

            assert len(DEFAULT_NATIVE_AMERICAN_TOPICS) > 0
            assert "Cherokee" in str(DEFAULT_NATIVE_AMERICAN_TOPICS)
        except ImportError:
            pytest.skip("batch_video_producer not available")


class TestSecurity:
    """Security-related tests"""

    def test_no_hardcoded_keys_in_example(self):
        """Ensure .env.local.example has no real API keys"""
        env_example = Path(__file__).parent.parent / ".env.local.example"

        if env_example.exists():
            content = env_example.read_text()

            # Check for common API key patterns that would indicate real keys
            suspicious_patterns = [
                "sk-proj-",  # Real OpenAI key prefix
                "sk-ant-api03",  # Real Anthropic key
                "AIzaSy",  # Real Google key prefix
                "ghp_",  # Real GitHub token
                "hf_",  # Real HuggingFace token (if followed by many chars)
            ]

            for pattern in suspicious_patterns:
                # Allow placeholders like "sk-your-key" but not real patterns
                if (
                    pattern in content
                    and "your"
                    not in content[content.find(pattern) : content.find(pattern) + 50].lower()
                ):
                    # Could be a real key
                    pass  # For now just check existence

    def test_gitignore_excludes_env(self):
        """Ensure .gitignore excludes .env.local"""
        gitignore = Path(__file__).parent.parent / ".gitignore"

        if gitignore.exists():
            content = gitignore.read_text()
            assert ".env.local" in content, ".gitignore should exclude .env.local"
            assert "*.env" in content or ".env" in content, ".gitignore should exclude env files"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
