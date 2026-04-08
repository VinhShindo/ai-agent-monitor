#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════
#  Student Advisor – Unified Startup Script
#  Starts Backend (FastAPI), Frontend (Vite), and OpenMAIC
#  and verifies they can talk to each other.
# ═══════════════════════════════════════════════════════
set -euo pipefail

# ─── Configuration ────────────────────────────────────
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
OPENMAIC_DIR="$PROJECT_ROOT/OpenMAIC"

BACKEND_PORT=11620
FRONTEND_PORT=11134
OPENMAIC_PORT=11177
BACKEND_URL="http://localhost:$BACKEND_PORT"
FRONTEND_URL="http://localhost:$FRONTEND_PORT"
OPENMAIC_URL="http://localhost:$OPENMAIC_PORT"

VENV_DIR="$BACKEND_DIR/venv"
PYTHON_BIN=""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color
BOLD='\033[1m'

# ─── Helper functions ─────────────────────────────────
log()  { echo -e "${CYAN}[$(date +'%H:%M:%S')]${NC} $1"; }
ok()   { echo -e "${GREEN}  ✔ $1${NC}"; }
warn() { echo -e "${YELLOW}  ⚠ $1${NC}"; }
fail() { echo -e "${RED}  ✘ $1${NC}"; }

_CLEANING=0
cleanup() {
    [[ $_CLEANING -eq 1 ]] && return
    _CLEANING=1
    trap - EXIT INT TERM   # disable trap to prevent re-entry
    echo ""
    log "${YELLOW}Shutting down...${NC}"
    if [[ -n "${BACKEND_PID:-}" ]]; then
        kill "$BACKEND_PID" 2>/dev/null && ok "Backend stopped" || true
        wait "$BACKEND_PID" 2>/dev/null || true
    fi
    if [[ -n "${FRONTEND_PID:-}" ]]; then
        kill "$FRONTEND_PID" 2>/dev/null && ok "Frontend stopped" || true
        wait "$FRONTEND_PID" 2>/dev/null || true
    fi
    if [[ -n "${OPENMAIC_PID:-}" ]]; then
        kill "$OPENMAIC_PID" 2>/dev/null && ok "OpenMAIC stopped" || true
        wait "$OPENMAIC_PID" 2>/dev/null || true
    fi
    echo -e "${GREEN}${BOLD}👋 Goodbye!${NC}"
    exit 0
}
trap cleanup EXIT INT TERM

wait_for_port() {
    local port=$1
    local name=$2
    local max_wait=${3:-30}
    local elapsed=0

    while ! curl -s "http://localhost:$port" > /dev/null 2>&1; do
        sleep 1
        elapsed=$((elapsed + 1))
        if [[ $elapsed -ge $max_wait ]]; then
            fail "$name did not start within ${max_wait}s on port $port"
            return 1
        fi
    done
    ok "$name is up on port $port (${elapsed}s)"
}

# ─── Banner ───────────────────────────────────────────
echo ""
echo -e "${BOLD}${BLUE}╔══════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}${BLUE}║     🎓 Student Advisor System Launcher       ║${NC}"
echo -e "${BOLD}${BLUE}╚══════════════════════════════════════════════╝${NC}"
echo ""

# ─── Pre-flight checks ───────────────────────────────
log "Running pre-flight checks..."

# Check venv
if [[ ! -d "$VENV_DIR" ]]; then
    fail "Python venv not found at $VENV_DIR"
    echo "   Run: python -m venv $VENV_DIR && source $VENV_DIR/bin/activate && pip install -r requirements.txt"
    exit 1
fi
ok "Python venv found"

if [[ -x "$VENV_DIR/bin/python" ]]; then
    PYTHON_BIN="$VENV_DIR/bin/python"
elif [[ -x "$VENV_DIR/Scripts/python.exe" ]]; then
    PYTHON_BIN="$VENV_DIR/Scripts/python.exe"
else
    fail "Python interpreter not found in $VENV_DIR"
    exit 1
fi
ok "Using Python: $PYTHON_BIN"

PYTHON_MM="$($PYTHON_BIN -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
if [[ "$PYTHON_MM" != "3.10" ]]; then
    fail "Unsupported Python $PYTHON_MM in venv. Stable target for this project is Python 3.10.x"
    echo "   Recreate env: cd $BACKEND_DIR && rm -rf venv && python3.10 -m venv venv"
    exit 1
fi
ok "Python version is compatible: $PYTHON_MM"

# Check node_modules
if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
    fail "node_modules not found"
    echo "   Run: cd $FRONTEND_DIR && npm install"
    exit 1
fi
ok "node_modules found"

# Check OpenMAIC prerequisites
if [[ ! -d "$OPENMAIC_DIR" ]]; then
    fail "OpenMAIC directory not found at $OPENMAIC_DIR"
    exit 1
fi
ok "OpenMAIC directory found"

if [[ ! -d "$OPENMAIC_DIR/node_modules" ]]; then
    fail "OpenMAIC node_modules not found"
    echo "   Run: cd $OPENMAIC_DIR && COREPACK_ENABLE_DOWNLOAD_PROMPT=0 pnpm install"
    exit 1
fi
ok "OpenMAIC node_modules found"

if ! command -v pnpm > /dev/null 2>&1; then
    fail "pnpm not found in PATH"
    echo "   Run: corepack enable"
    exit 1
fi
ok "pnpm found"

# Check .env files
if [[ -f "$BACKEND_DIR/.env" ]]; then
    ok "Backend .env found"
else
    warn "Backend .env not found – using defaults"
fi

if [[ -f "$FRONTEND_DIR/.env" ]]; then
    ok "Frontend .env found"
else
    warn "Frontend .env not found – creating with default API URL"
    echo "VITE_API_URL=http://localhost:$BACKEND_PORT" > "$FRONTEND_DIR/.env"
    ok "Created frontend .env"
fi

# Verify frontend .env points to correct backend port
# CURRENT_API_URL=$(grep -oP 'VITE_API_URL=\K.*' "$FRONTEND_DIR/.env" 2>/dev/null || echo "")
# if [[ "$CURRENT_API_URL" != *":$BACKEND_PORT"* ]]; then
#     warn "Frontend .env VITE_API_URL ($CURRENT_API_URL) doesn't match backend port $BACKEND_PORT"
#     echo "VITE_API_URL=http://localhost:$BACKEND_PORT" > "$FRONTEND_DIR/.env"
#     ok "Fixed frontend .env → VITE_API_URL=http://localhost:$BACKEND_PORT"
# fi

# Check if ports are available
if lsof -i :"$BACKEND_PORT" > /dev/null 2>&1; then
    warn "Port $BACKEND_PORT is already in use — killing existing process"
    fuser -k "$BACKEND_PORT/tcp" 2>/dev/null || true
    sleep 1
fi
if lsof -i :"$FRONTEND_PORT" > /dev/null 2>&1; then
    warn "Port $FRONTEND_PORT is already in use — killing existing process"
    fuser -k "$FRONTEND_PORT/tcp" 2>/dev/null || true
    sleep 1
fi
if lsof -i :"$OPENMAIC_PORT" > /dev/null 2>&1; then
    warn "Port $OPENMAIC_PORT is already in use — killing existing process"
    fuser -k "$OPENMAIC_PORT/tcp" 2>/dev/null || true
    sleep 1
fi

# ─── Start Backend ────────────────────────────────────
echo ""
log "${BOLD}Starting Backend (FastAPI + Uvicorn)...${NC}"
(
    cd "$BACKEND_DIR"

    # Force the intended venv to avoid leaked shell env from other projects.
    export VIRTUAL_ENV="$VENV_DIR"
    export PATH="$VENV_DIR/bin:$PATH"

    # Optional global GPU disable switch.
    # Keep GPU visible by default so RAG/SentenceTransformer can use CUDA.
    if [[ "${AI_DISABLE_GPU:-0}" == "1" ]]; then
        export CUDA_VISIBLE_DEVICES="-1"
    fi

    UVICORN_ARGS=(main:app --host 0.0.0.0 --port "$BACKEND_PORT")
    if [[ "${DEV_RELOAD:-0}" == "1" ]]; then
        UVICORN_ARGS+=(--reload)
    fi

    "$PYTHON_BIN" -m uvicorn "${UVICORN_ARGS[@]}" 2>&1 | \
        sed "s/^/${YELLOW}[BE] ${NC}/"
) &
BACKEND_PID=$!
log "Backend PID: $BACKEND_PID"

# Wait for backend to be ready
wait_for_port "$BACKEND_PORT" "Backend" 120 || exit 1

# ─── Verify Backend Health ────────────────────────────
log "Verifying backend health..."
HEALTH=$(curl -s "$BACKEND_URL/health" 2>/dev/null || echo '{"status":"error"}')
if echo "$HEALTH" | grep -q '"healthy"'; then
    ok "Backend health check passed: $HEALTH"
else
    warn "Backend health check response: $HEALTH"
fi

# ─── Start Frontend ──────────────────────────────────
echo ""
log "${BOLD}Starting Frontend (Vite dev server)...${NC}"
(
    cd "$FRONTEND_DIR"
    npm run dev 2>&1 | sed "s/^/${BLUE}[FE] ${NC}/"
) &
FRONTEND_PID=$!
log "Frontend PID: $FRONTEND_PID"

# Wait for frontend to be ready
wait_for_port "$FRONTEND_PORT" "Frontend" 30 || exit 1

# ─── Start OpenMAIC ─────────────────────────────────
echo ""
log "${BOLD}Starting OpenMAIC (Next.js dev server)...${NC}"
(
    cd "$OPENMAIC_DIR"
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0 pnpm dev 2>&1 | sed "s/^/${BLUE}[OM] ${NC}/"
) &
OPENMAIC_PID=$!
log "OpenMAIC PID: $OPENMAIC_PID"

# Wait for OpenMAIC to be ready
wait_for_port "$OPENMAIC_PORT" "OpenMAIC" 90 || exit 1

# ─── Connection Test ─────────────────────────────────
echo ""
log "${BOLD}Running connection test...${NC}"

# Test CORS by simulating a browser request from frontend
CORS_TEST=$(curl -s -o /dev/null -w "%{http_code}" \
    -H "Origin: http://localhost:$FRONTEND_PORT" \
    -H "Access-Control-Request-Method: GET" \
    -X OPTIONS \
    "$BACKEND_URL/health" 2>/dev/null || echo "000")

if [[ "$CORS_TEST" == "200" ]]; then
    ok "CORS test passed (OPTIONS /health → $CORS_TEST)"
else
    warn "CORS test returned: $CORS_TEST (may still work)"
fi

# Test actual API call
API_TEST=$(curl -s -o /dev/null -w "%{http_code}" "$BACKEND_URL/" 2>/dev/null || echo "000")
if [[ "$API_TEST" == "200" ]]; then
    ok "API root test passed (GET / → $API_TEST)"
else
    fail "API root test failed ($API_TEST)"
fi

# Test OpenMAIC
OPENMAIC_TEST=$(curl -s -o /dev/null -w "%{http_code}" "$OPENMAIC_URL" 2>/dev/null || echo "000")
if [[ "$OPENMAIC_TEST" == "200" ]]; then
    ok "OpenMAIC test passed (GET / → $OPENMAIC_TEST)"
else
    warn "OpenMAIC test returned: $OPENMAIC_TEST"
fi

# ─── Ready! ──────────────────────────────────────────
echo ""
echo -e "${BOLD}${GREEN}╔══════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}${GREEN}║          🚀 System is READY!                 ║${NC}"
echo -e "${BOLD}${GREEN}╠══════════════════════════════════════════════╣${NC}"
echo -e "${BOLD}${GREEN}║  Frontend: ${CYAN}http://localhost:$FRONTEND_PORT${GREEN}          ║${NC}"
echo -e "${BOLD}${GREEN}║  Backend:  ${CYAN}http://localhost:$BACKEND_PORT${GREEN}         ║${NC}"
echo -e "${BOLD}${GREEN}║  OpenMAIC: ${CYAN}http://localhost:$OPENMAIC_PORT${GREEN}       ║${NC}"
echo -e "${BOLD}${GREEN}║  API Docs: ${CYAN}http://localhost:$BACKEND_PORT/docs${GREEN}    ║${NC}"
echo -e "${BOLD}${GREEN}╠══════════════════════════════════════════════╣${NC}"
echo -e "${BOLD}${GREEN}║  Press ${RED}Ctrl+C${GREEN} to stop all servers          ║${NC}"
echo -e "${BOLD}${GREEN}╚══════════════════════════════════════════════╝${NC}"
echo ""

# Wait for either process to exit
wait
