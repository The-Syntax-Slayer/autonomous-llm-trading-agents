"""
Test suite initialization file.
"""

import sys
from pathlib import Path

# Add src directory to Python path for testing
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Test configuration and fixtures can be added here
