#!/bin/bash

# Start PIANO Simulation
# Full Project Sid architecture with procedural fantasy map

echo "========================================"
echo "PIANO SIMULATION - Project Sid"
echo "========================================"
echo ""

# Load .env file if it exists
if [ -f .env ]; then
    echo "Loading API key from .env file..."
    export $(grep -v '^#' .env | xargs)
    echo "✓ Environment variables loaded"
else
    echo "No .env file found. Checking for OPENAI_API_KEY..."
fi

echo ""
echo "Starting simulation..."
echo ""

# Check if API key is set
if [ -z "$OPENAI_API_KEY" ]; then
    echo "WARNING: OPENAI_API_KEY not set!"
    echo "The simulation will run but agents won't use GPT-4o for decisions."
    echo ""
    echo "To fix this, create a .env file with:"
    echo "  OPENAI_API_KEY=sk-your-key-here"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo "✓ OpenAI API key found"
    echo "✓ AI decisions enabled"
fi

# Run simulation with default parameters
python3 run_piano_simulation.py \
    --agents 10 \
    --ticks 100 \
    --map-size 100

echo ""
echo "Simulation ended."

