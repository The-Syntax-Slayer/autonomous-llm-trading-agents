#!/usr/bin/env python3
"""
Quick start script for running the LLM Trading Agents simulation.

This script provides a simple way to run the simulation with minimal setup.
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

def main():
    """Run the trading simulation."""
    print("🚀 Starting LLM Trading Agents Simulation")
    print("=" * 50)
    
    try:
        # Import main simulation
        from main import main as run_simulation
        import asyncio
        
        # Run the simulation
        asyncio.run(run_simulation())
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("\n💡 To fix this, install dependencies with:")
        print("uv sync")
        print("or")
        print("pip install -r requirements.txt")
        return 1
        
    except Exception as e:
        print(f"❌ Simulation error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
