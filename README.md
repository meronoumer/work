# Go Clarifi MCP

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg) ![Build Status](https://img.shields.io/badge/build-development-orange) ![Python](https://img.shields.io/badge/python-3.10%2B-green)

**Enables LLMs and AI agents to interface with physics-based insurance modeling engines via the Model Context Protocol (MCP). Includes deterministic simulations for Property & Casualty risk, Market Dynamics, and Claims Friction, empowering enterprise models to execute underwriting scans and quantify operational volatility.**

---

## 🚀 Overview

Go Clarifi is a **Model Context Protocol (MCP)** server that acts as a physics-differentiated logic layer for the insurance enterprise. It bridges Large Language Models (LLMs) with deterministic physics engines, allowing AI agents to "think" in terms of mass, gravity, and entropy when analyzing risk.

This **v1.0.0** release is a **Source Distribution** designed for internal development team inspection. It exposes the core logic layers in standard Python to facilitate code review and integration testing before production hardening.

## ✨ Key Features

* **Underwriting Physics:** Quantifies portfolio risk using deterministic mass/gravity models.
* **Market Dynamics:** Simulates hard vs. soft market cycles using entropy and friction logic.
* **Claims Simulation:** Models operational drag and severity using non-linear Langevin dynamics.
* **MCP Integration:** Native tools (`run_underwriting_scan`, `simulate_claims_friction`) ready for AI agent consumption.

## 📂 Repository Structure

```text
go-clarifi-mcp/
├── src/
│   └── clarifi/
│       ├── Physics/          # Core Engines (Market, Adjuster, Causality)
│       ├── gateway.py        # MCP Server Entry Point
│       └── __init__.py
├── pyproject.toml            # Build Configuration
├── .env                      # API Secrets (Ignored by Git)
└── README.md                 # Documentation

🛠️ Installation
This project is configured for Editable Mode, allowing for rapid development and testing without constant rebuilding.

Prerequisites
Python 3.10 or higher.

Claude Desktop (for end-to-end testing).

Setup Steps
Clone the repository:

Bash

git clone <repository-url>
cd go-clarifi-mcp
Create and activate a virtual environment:

Bash

python -m venv venv
# Windows:
.\venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
Install dependencies in Editable Mode:

Bash

pip install -e .
Configure Security: Create a .env file in the root directory (do not commit this file):

Ini, TOML

# .env
CLARIFI_API_KEY=your_development_key_here
🔌 Connecting to Claude Desktop
To allow Claude to use the Go Clarifi engines, add the following configuration to your MCP settings.

Config Location: %APPDATA%\Claude\claude_desktop_config.json

JSON

{
  "mcpServers": {
    "go-clarifi": {
      "command": "C:\\Users\\chris\\go-clarifi-mcp\\venv\\Scripts\\python.exe",
      "args": [
        "C:\\Users\\chris\\go-clarifi-mcp\\src\\clarifi\\gateway.py"
      ]
    }
  }
}
> Note: Update the paths above to match your actual folder location.

🧪 Usage Examples
Once the server is connected, you can prompt Claude with requests like:

"Run an underwriting scan on a $50M commercial property portfolio with high regional volatility."

"Simulate the claims friction for a sudden influx of 5,000 complex casualty claims."

⚠️ Limitations (v1.0.0)
Security: This build contains source code (.py) for inspection. It is not obfuscated. Do not deploy this specific build to insecure external environments.

Performance: Optimized for inspection and debugging, not high-frequency trading latency.
