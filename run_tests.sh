#!/bin/bash
set -e

cd ~/Documents/WorkSpace/scripts/ballet_estimate
source venv/bin/activate

# Kill any existing server on port 5001
lsof -ti:5001 | xargs kill -9 2>/dev/null || true

# Start server in background
python app.py &
SERVER_PID=$!
sleep 3  # Wait for server to start

echo "Server started (PID $SERVER_PID)"

# Run tests
pytest tests/ -v --tb=short
TEST_EXIT=$?

# Kill server
kill $SERVER_PID 2>/dev/null

exit $TEST_EXIT
