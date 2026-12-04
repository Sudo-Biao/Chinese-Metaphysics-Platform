#!/usr/bin/env bash
# =============================================================================
# start.sh — 八卦推演 One-click launcher
# =============================================================================
# Usage:
#   ./start.sh          — start both backend + frontend (dev mode)
#   ./start.sh backend  — backend only
#   ./start.sh frontend — frontend only
#   ./start.sh stop     — kill all launched processes
#   ./start.sh install  — install / update all dependencies only
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR"
FRONTEND_DIR="$SCRIPT_DIR/frontend"
VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python"

BACKEND_PORT=8888
FRONTEND_PORT=5173

RUN_DIR="$SCRIPT_DIR/.run/unix"
BACKEND_PID_FILE="$RUN_DIR/backend.pid"
FRONTEND_PID_FILE="$RUN_DIR/frontend.pid"
source "$SCRIPT_DIR/scripts/unix_process_guard.sh"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

banner() {
  echo -e "${CYAN}"
  echo "  ╔══════════════════════════════════════════════╗"
  echo "  ║          八 卦 推 演  BaGua System           ║"
  echo "  ║  八字 · 六爻 · 奇门遁甲 · 风水 · 择日       ║"
  echo "  ╚══════════════════════════════════════════════╝"
  echo -e "${NC}"
}

log()     { echo -e "${GREEN}[✓]${NC} $*"; }
warn()    { echo -e "${YELLOW}[!]${NC} $*"; }
error()   { echo -e "${RED}[✗]${NC} $*"; exit 1; }
info()    { echo -e "${CYAN}[→]${NC} $*"; }

# ─────────────────────────────────────────────
# Dependency check
# ─────────────────────────────────────────────
check_python() {
  if ! command -v python3 &>/dev/null; then
    error "Python 3.10+ is required. Install from https://www.python.org"
  fi
  PY_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
  info "Python $PY_VER detected"
}

check_node() {
  if ! command -v node &>/dev/null; then
    error "Node.js 20.19+ (20.x) or 22.12+ is required. Install from https://nodejs.org"
  fi
  node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit((a===20&&b>=19)||(a===22&&b>=12)||a>22?0:1)' || error "Node version is unsupported by Vite"
  NODE_VER=$(node --version)
  info "Node $NODE_VER detected"
}

check_npm() {
  if ! command -v npm &>/dev/null; then
    error "npm is required (bundled with Node.js)"
  fi
}

# ─────────────────────────────────────────────
# Install dependencies
# ─────────────────────────────────────────────
install_backend() {
  info "Installing Python dependencies..."
  cd "$BACKEND_DIR"

  if [[ ! -x "$VENV_PYTHON" ]]; then
    python3 -m venv "$SCRIPT_DIR/.venv"
    log "Created project virtual environment at .venv"
  fi
  "$VENV_PYTHON" -m pip install -r requirements.txt -q
  "$VENV_PYTHON" "$SCRIPT_DIR/scripts/check_backend_dependencies.py"
  "$VENV_PYTHON" -m pip check
  log "Backend dependencies installed"
}

install_frontend() {
  info "Installing Node dependencies..."
  cd "$FRONTEND_DIR"
  npm ci --no-fund
  node "$SCRIPT_DIR/scripts/check_frontend_dependencies.cjs"
  log "Frontend dependencies installed"
}

install_all() {
  check_python
  check_node
  check_npm
  install_backend
  install_frontend
  log "All dependencies ready"
}

# ─────────────────────────────────────────────
# Environment setup
# ─────────────────────────────────────────────
setup_env() {
  ENV_FILE="$BACKEND_DIR/.env"
  if [[ ! -f "$ENV_FILE" ]]; then
    if [[ -f "$BACKEND_DIR/.env.example" ]]; then
      cp "$BACKEND_DIR/.env.example" "$ENV_FILE"
      warn ".env not found — created from .env.example. Edit $ENV_FILE as needed."
    fi
  fi
}

# ─────────────────────────────────────────────
# Wait for port to open
# ─────────────────────────────────────────────
wait_for_port() {
  local port=$1 label=$2 retries=20
  info "Waiting for $label on :$port ..."
  for ((i=0; i<retries; i++)); do
    if curl -s "http://localhost:$port/health" &>/dev/null || \
       curl -s "http://localhost:$port"        &>/dev/null; then
      log "$label is up → http://localhost:$port"
      return 0
    fi
    sleep 1
  done
  warn "$label did not respond in ${retries}s — check logs"
  return 1
}

# ─────────────────────────────────────────────
# Start backend
# ─────────────────────────────────────────────
start_backend() {
  cd "$BACKEND_DIR"
  process_start_stamp "$$" >/dev/null || error "Cannot verify process start times on this system"
  (umask 077; mkdir -p "$RUN_DIR")

  if [[ ! -x "$VENV_PYTHON" ]] || ! "$VENV_PYTHON" "$SCRIPT_DIR/scripts/check_backend_dependencies.py" || ! "$VENV_PYTHON" -m pip check; then
    install_backend
  fi

  stop_owned_process "$BACKEND_PID_FILE" "$SCRIPT_DIR" || error "Cannot verify the previous backend; no unknown process was stopped"

  info "Starting FastAPI backend on :$BACKEND_PORT ..."
  nohup "$VENV_PYTHON" -m uvicorn main:app \
    --host 127.0.0.1 \
    --port "$BACKEND_PORT" \
    --reload \
    --log-level info \
    > "$RUN_DIR/backend.log" 2>&1 &

  BACKEND_PID=$!
  save_owned_process "$BACKEND_PID" "$BACKEND_PID_FILE" "$SCRIPT_DIR" || error "Could not record backend ownership; inspect $RUN_DIR/backend.log"
  log "Backend PID: $BACKEND_PID  |  Logs: $RUN_DIR/backend.log"

  wait_for_port "$BACKEND_PORT" "Backend"
}

# ─────────────────────────────────────────────
# Start frontend
# ─────────────────────────────────────────────
start_frontend() {
  cd "$FRONTEND_DIR"
  process_start_stamp "$$" >/dev/null || error "Cannot verify process start times on this system"
  (umask 077; mkdir -p "$RUN_DIR")

  if ! node "$SCRIPT_DIR/scripts/check_frontend_dependencies.cjs"; then
    install_frontend
  fi

  stop_owned_process "$FRONTEND_PID_FILE" "$SCRIPT_DIR" || error "Cannot verify the previous frontend; no unknown process was stopped"

  info "Starting Vite frontend on :$FRONTEND_PORT ..."
  nohup node "$FRONTEND_DIR/node_modules/vite/bin/vite.js" --host 127.0.0.1 --port "$FRONTEND_PORT" --strictPort \
    > "$RUN_DIR/frontend.log" 2>&1 &

  FRONTEND_PID=$!
  save_owned_process "$FRONTEND_PID" "$FRONTEND_PID_FILE" "$SCRIPT_DIR" || error "Could not record frontend ownership; inspect $RUN_DIR/frontend.log"
  log "Frontend PID: $FRONTEND_PID  |  Logs: $RUN_DIR/frontend.log"

  wait_for_port "$FRONTEND_PORT" "Frontend"
}

# ─────────────────────────────────────────────
# Stop all
# ─────────────────────────────────────────────
stop_all() {
  info "Stopping all bagua processes..."
  local failed=0
  stop_owned_process "$BACKEND_PID_FILE" "$SCRIPT_DIR" || failed=1
  stop_owned_process "$FRONTEND_PID_FILE" "$SCRIPT_DIR" || failed=1
  [[ "$failed" -eq 0 ]] || { warn "Unverified process records preserved; no unknown process was stopped"; return 1; }
  log "Owned services received stop requests"
}

# ─────────────────────────────────────────────
# Print status summary
# ─────────────────────────────────────────────
print_summary() {
  echo ""
  echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
  echo -e "${BOLD}  Services Running${NC}"
  echo -e "  ${GREEN}●${NC} Backend API  →  http://localhost:${BACKEND_PORT}"
  echo -e "  ${GREEN}●${NC} API Docs     →  http://localhost:${BACKEND_PORT}/docs"
  echo -e "  ${GREEN}●${NC} Frontend     →  http://localhost:${FRONTEND_PORT}"
  echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
  echo -e "  Press ${YELLOW}Ctrl+C${NC} or run ${CYAN}./start.sh stop${NC} to quit"
  echo ""
}

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
banner
MODE="${1:-all}"

case "$MODE" in
  install)
    install_all
    ;;
  backend)
    check_python
    setup_env
    start_backend
    print_summary
    ;;
  frontend)
    check_node
    check_npm
    start_frontend
    print_summary
    ;;
  stop)
    stop_all
    ;;
  all | *)
    check_python
    check_node
    check_npm
    setup_env

    start_backend
    start_frontend
    print_summary

    # Keep script alive so Ctrl+C cleans up
    trap stop_all EXIT INT TERM
    info "Running. Logs: $RUN_DIR/backend.log  $RUN_DIR/frontend.log"
    tail -f "$RUN_DIR/backend.log" "$RUN_DIR/frontend.log" 2>/dev/null
    ;;
esac
