"""Fixture loading utility for WHOOP Mock Service."""

import json
from pathlib import Path
from typing import Any, Callable, TypeVar

T = TypeVar("T")


class FixtureLoader:
    """Load fixture data from JSON files or fall back to generators."""

    def __init__(self, fixtures_dir: Path | None = None):
        """Initialize fixture loader with fixtures directory."""
        if fixtures_dir is None:
            fixtures_dir = Path(__file__).parent / "fixtures"
        self.fixtures_dir = fixtures_dir

    def load_or_generate(
        self,
        fixture_name: str,
        generator_func: Callable[..., T],
        *args: Any,
        **kwargs: Any,
    ) -> T:
        """
        Load data from fixture file if it exists, otherwise use generator.

        Args:
            fixture_name: Name of the fixture file (without .json extension)
            generator_func: Function to generate data if fixture doesn't exist
            *args: Positional arguments to pass to generator function
            **kwargs: Keyword arguments to pass to generator function

        Returns:
            Data from fixture file or generated data
        """
        fixture_path = self.fixtures_dir / f"{fixture_name}.json"

        if fixture_path.exists():
            try:
                with open(fixture_path) as f:
                    data = json.load(f)
                    print(f"✅ Loaded fixture: {fixture_name}.json")
                    return data
            except (json.JSONDecodeError, OSError) as e:
                print(f"⚠️  Failed to load fixture {fixture_name}.json: {e}")
                print(f"   Falling back to generator...")
                return generator_func(*args, **kwargs)
        else:
            return generator_func(*args, **kwargs)


# Global fixture loader instance
fixture_loader = FixtureLoader()
