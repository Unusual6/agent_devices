#!/bin/sh
export LANGGRAPH_RUNTIME_EDITION=postgres

#export LANGSERVE_GRAPHS='{"agent": "/deps/app/src/agent/graph.py:graph"}'

# 检查 PORT 是否已设置，如果未设置，则将其设置为 8000
: ${PORT:=2010}

export LANGSERVE_CONFIG="langgraph.json"

exec uvicorn src.main:langgraph_app --host 0.0.0.0 --port $PORT --no-access-log --timeout-graceful-shutdown 360000 $RELOAD