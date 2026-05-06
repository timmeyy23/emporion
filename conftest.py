"""Add project root to sys.path so 'agents' is importable during tests."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
