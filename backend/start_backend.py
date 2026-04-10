#!/usr/bin/env python3
"""Startup script for the Compliance Intelligence System backend."""
import subprocess
import sys
import os
import argparse


def check_ollama():
    """Check if Ollama is installed and running."""
    try:
        import httpx
        response = httpx.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            print("✓ Ollama is running")
            print(f"  Available models: {[m['name'] for m in models]}")
            return True
    except Exception:
        pass
    
    print("✗ Ollama is not running or not installed")
    print("  Please install Ollama from: https://ollama.com")
    print("  Then run: ollama serve")
    print("  And pull a model: ollama pull llama3.2:3b")
    return False


def install_dependencies():
    """Install Python dependencies."""
    print("Installing dependencies...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print(f"Failed to install dependencies: {result.stderr}")
        return False
    print("✓ Dependencies installed")
    return True


def start_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Start the FastAPI server."""
    print(f"\nStarting server on {host}:{port}...")
    
    cmd = [
        sys.executable, "-m", "uvicorn",
        "app.main:app",
        "--host", host,
        "--port", str(port)
    ]
    
    if reload:
        cmd.append("--reload")
    
    subprocess.run(cmd)


def main():
    parser = argparse.ArgumentParser(description="Start Compliance Intelligence System")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    parser.add_argument("--skip-ollama-check", action="store_true", help="Skip Ollama check")
    parser.add_argument("--install", action="store_true", help="Install dependencies first")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("Compliance Intelligence System - Backend")
    print("=" * 60)
    
    # Check if we're in the right directory
    if not os.path.exists("app/main.py"):
        print("Error: Please run this script from the backend directory")
        sys.exit(1)
    
    # Install dependencies if requested
    if args.install:
        if not install_dependencies():
            sys.exit(1)
    
    # Check Ollama
    if not args.skip_ollama_check:
        check_ollama()
        print()
    
    # Start server
    start_server(args.host, args.port, args.reload)


if __name__ == "__main__":
    main()
