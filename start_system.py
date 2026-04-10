#!/usr/bin/env python3
"""
Startup script for Compliance Intelligence System.
This script starts both the backend and serves the frontend.
"""
import subprocess
import sys
import os
import argparse
import time
import webbrowser
from pathlib import Path


def print_banner():
    """Print the system banner."""
    print("=" * 70)
    print("""
   ____                      _ _           _   _
  / ___|___  _ __ ___  _ __ (_) | __ _ ___| |_(_)_ __   __ _
 | |   / _ \| '_ ` _ \| '_ \| | |/ _` / __| __| | '_ \ / _` |
 | |__| (_) | | | | | | |_) | | | (_| \__ \ |_| | | | | (_| |
  \____\___/|_| |_| |_| .__/|_|_|\__,_|___/\__|_|_| |_|\__, |
                      |_|                              |___/
    _   _ ___  ___ _ __ ___
   | | | / __|/ _ \ '__/ __|
   | |_| \__ \  __/ |  \__ \
    \__,_|___/\___|_|  |___/
""")
    print("=" * 70)
    print("AI-Driven Compliance Document Analysis System")
    print("100% Local - No API Keys Required")
    print("=" * 70)
    print()


def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 9):
        print("❌ Python 3.9 or higher is required")
        print(f"   Current version: {sys.version_info.major}.{sys.version_info.minor}")
        return False
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    return True


def check_ollama():
    """Check if Ollama is installed and running."""
    try:
        import httpx
        response = httpx.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            print("✓ Ollama is running")
            if models:
                print(f"  Available models: {[m['name'] for m in models]}")
            else:
                print("  ⚠ No models found. Run: ollama pull llama3.2:3b")
            return True
    except Exception as e:
        pass
    
    print("⚠ Ollama is not running or not installed")
    print("  Please install Ollama from: https://ollama.com")
    print("  Then run: ollama serve")
    print("  And pull a model: ollama pull llama3.2:3b")
    return False


def install_backend_dependencies():
    """Install Python dependencies."""
    backend_dir = Path(__file__).parent / "backend"
    req_file = backend_dir / "requirements.txt"
    
    if not req_file.exists():
        print("❌ requirements.txt not found")
        return False
    
    print("Installing backend dependencies...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(req_file)],
        capture_output=True,
        text=True,
        cwd=str(backend_dir)
    )
    
    if result.returncode != 0:
        print(f"❌ Failed to install dependencies:")
        print(result.stderr)
        return False
    
    print("✓ Backend dependencies installed")
    return True


def start_backend(host, port):
    """Start the FastAPI backend server."""
    backend_dir = Path(__file__).parent / "backend"
    
    print(f"\n🚀 Starting backend server on http://{host}:{port}")
    print("-" * 70)
    
    cmd = [
        sys.executable, "-m", "uvicorn",
        "app.main:app",
        "--host", host,
        "--port", str(port),
        "--reload"
    ]
    
    try:
        subprocess.run(cmd, cwd=str(backend_dir))
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down...")
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser(
        description="Start Compliance Intelligence System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start with default settings
  python start_system.py
  
  # Start on different port
  python start_system.py --port 8080
  
  # Install dependencies first
  python start_system.py --install
  
  # Skip Ollama check
  python start_system.py --skip-ollama-check
        """
    )
    
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to (default: 8000)")
    parser.add_argument("--install", action="store_true", help="Install dependencies first")
    parser.add_argument("--skip-ollama-check", action="store_true", help="Skip Ollama health check")
    parser.add_argument("--no-browser", action="store_true", help="Don't open browser automatically")
    
    args = parser.parse_args()
    
    print_banner()
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Check Ollama
    if not args.skip_ollama_check:
        check_ollama()
        print()
    
    # Install dependencies if requested
    if args.install:
        if not install_backend_dependencies():
            sys.exit(1)
        print()
    
    # Open browser after a short delay
    if not args.no_browser:
        def open_browser():
            time.sleep(2)
            webbrowser.open(f"http://localhost:{args.port}")
        
        import threading
        threading.Thread(target=open_browser, daemon=True).start()
    
    # Start backend (which also serves frontend)
    start_backend(args.host, args.port)


if __name__ == "__main__":
    main()
