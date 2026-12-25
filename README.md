# Multi-Agent Travel Planner System

A Travel Planner : Multi-agent system helps in planning itinerary with flight and hotel rooms selections as per your budget, location and time

## Features
- flight agent : helps you provide various flight options for your travel journey/plan
- hotel agent : select or provide multiple options as per your budget and best options

## Prerequisites
- Python 3.10+ 
- Langchain
- Langgraph
- PostgresSql DB
- API Keys ( Groq, serpapi, tavily)

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/aadityapritam001/Multi-agent-travel-planner.git
   cd Multi-agent-travel-planner
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   Create a `.env` file in the root directory and add:
   ```env
   API_KEY=your_api_key_here
   ```

## Usage

Run the main application:
```bash
python3 main.py
```


