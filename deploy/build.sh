#!/usr/bin/env bash
# PromptWorld's image and container.
#
#   build.sh stage <folder>   lay out what the image is built from, in an empty folder, and build nothing
#   build.sh build            lay it out and build the image
#   build.sh boot             start a container and print the address to open
#   build.sh test             try the running container from inside: page, agents, one turn, one piece of work handed on
#   build.sh url              print the address again
#   build.sh stop             take the container away; its volumes, the agents and their conversations, stay
#
# What it reads from the environment: PROMPTWORLD_PORT (3858) · PROMPTWORLD_IMAGE · PROMPTWORLD_NAME · PROMPTWORLD_KEY (made
# when none is given) · MINIMAX_API_KEY or PROMPTWORLD_TOKEN, the provider's key · PROMPTWORLD_MODEL ·
# PROMPTWORLD_TOME_ROOT and SKILLTOME_CONFIG, a folder and the tome's configuration inside it, shown to the agents to read
# only · PROMPTWORLD_COPY_LOGIN=1, to bring this machine's Claude Code login in · PROMPTWORLD_SOURCES, a checkout that holds
# the packages; without one they are cloned from their public repositories.
set -euo pipefail

APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE="${PROMPTWORLD_IMAGE:-promptworld:latest}"
NAME="${PROMPTWORLD_NAME:-promptworld}"
PORT="${PROMPTWORLD_PORT:-3858}"
SOURCES="${PROMPTWORLD_SOURCES:-$(cd "$APP/../.." && pwd)}"
PUBLIC="https://github.com/sancovp"

# take <folder in the context> <path in a checkout> <public repository> [folder in that repository]
take() {
  local to="$CTX/$1" from="$SOURCES/$2" clone
  mkdir -p "$to"
  if [ ! -d "$from" ]; then
    clone="$(mktemp -d)"
    if ! git clone --quiet --depth 1 "$PUBLIC/$3.git" "$clone/r" 2>/dev/null; then
      echo "[stage] $1: neither in $SOURCES nor public as $3 — left out" >&2
      rm -rf "$clone"; return 0
    fi
    from="$clone/r/${4:-}"
  fi
  echo "[stage] $1: from $from"
  copy "$from" "$to"
  case "$1" in packages/*) rm -rf "${to:?}/tests" ;; esac   # nothing in the image runs them, and their made-up keys look like real ones
  if [ -n "${clone:-}" ]; then rm -rf "$clone"; fi
}

# copy <from> <to> — a folder's files, without what tools and running instances leave in it
copy() {
  tar -C "$1" --exclude=.git --exclude=node_modules --exclude=dist --exclude=__pycache__ --exclude=.pytest_cache --exclude='*.pyc' --exclude=.venv \
      --exclude=.promptworld --exclude=.env --exclude=.credentials.json -cf - . | tar -C "$2" -xf -
  # taken away after, since a tar may read `./.claude` as any `.claude`, and a wizard's own is part of it
  rm -rf "${2:?}/workspace" "${2:?}/context" "${2:?}/.claude"
}

stage() {
  CTX="$1"
  mkdir -p "$CTX"
  if [ -n "$(ls -A "$CTX")" ]; then echo "[stage] $CTX is not empty" >&2; exit 1; fi
  mkdir -p "$CTX/app" "$CTX/packages" "$CTX/plugins"
  copy "$APP" "$CTX/app"
  rm -f "$CTX/app/promptworld.json"          # this machine's own settings stay here
  take packages/cave       application/cave                        cave
  take packages/sdna       base/sdna                               sdna
  take packages/cave-teams application/cave-teams                  cave-teams
  take packages/skilltree  base/skilltree                          skilltree
  take packages/chainaios  base/chaincompiler/packages/chainaios   chaincompiler packages/chainaios
  take plugins/skilltome     base/skilltome/plugin          skilltome plugin
  take plugins/paia-base-kit base/paia-base-kit/plugin      paia-base-kit
  take plugins/cave-teams    application/cave-teams/plugin  cave-teams plugin
}

# what_goes_in <context> — holds what the image would take against the one list of what stays home: notes, rules for our own agents,
# keys. Such a file is left out, and a key stops the build. goes-in.json names what looks like one and is part of the program.
what_goes_in() {
  local look="$SOURCES/deployment/scripts/what_stays/image.py"
  if [ ! -f "$look" ] && [ -d "$SOURCES/application/cave" ]; then
    echo "[build] this checkout holds the packages and not $look: bring it in first, so that what goes in is looked at" >&2; return 1
  elif [ ! -f "$look" ]; then   # somebody's own build, from the public repositories
    echo "[build] nobody has looked at what goes in: the check is not in $SOURCES" >&2; return 0
  fi
  python3 "$look" "$1" --dockerfile "$APP/deploy/Dockerfile" --lets "$APP/deploy/goes-in.json" --leave-out >"$1.said" 2>&1 || { tail -20 "$1.said" >&2; rm -f "$1.said"; return 1; }
  grep -E '^left out of the image|go in;' "$1.said" | sed 's/^/[build] /' || head -1 "$1.said"; rm -f "$1.said"
}

build() {
  local ctx; ctx="$(mktemp -d)"
  trap 'rm -rf "'"$ctx"'"' EXIT
  stage "$ctx"
  what_goes_in "$ctx"
  docker build -t "$IMAGE" -f "$APP/deploy/Dockerfile" "$ctx"
  echo "[build] $IMAGE"
}

url() {
  local key; key="$(docker exec "$NAME" printenv PROMPTWORLD_KEY)"
  echo "http://localhost:$(docker port "$NAME" 3858/tcp | head -1 | sed 's/.*://')/?key=$key"
}

boot() {
  export PROMPTWORLD_KEY="${PROMPTWORLD_KEY:-$(od -An -tx1 -N16 /dev/urandom | tr -d ' \n')}"
  # a name alone after -e is given with its value from here, so no key stands in a command line
  local args=(--name "$NAME" -p "127.0.0.1:$PORT:3858" -e PROMPTWORLD_KEY -v "$NAME-instance:/instance" -v "$NAME-claude:/home/ceo/.claude")
  local v
  for v in PROMPTWORLD_TOKEN MINIMAX_API_KEY PROMPTWORLD_BASE_URL PROMPTWORLD_MODEL PROMPTWORLD_TURN_SECONDS; do
    if [ -n "${!v:-}" ]; then args+=(-e "$v"); fi
  done
  if [ -n "${PROMPTWORLD_TOME_ROOT:-}" ]; then
    local root config
    root="$(cd "$PROMPTWORLD_TOME_ROOT" && pwd -P)"
    config="$(cd "$(dirname "${SKILLTOME_CONFIG:?name the configuration of the tome in PROMPTWORLD_TOME_ROOT}")" && pwd -P)/$(basename "$SKILLTOME_CONFIG")"
    case "$config" in "$root"/*) ;; *) echo "[boot] $config is not in $root" >&2; exit 1 ;; esac
    args+=(-v "$root:/tome:ro" -e "SKILLTOME_CONFIG=/tome/${config#"$root"/}")
  fi
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  docker create "${args[@]}" "$IMAGE" >/dev/null
  if [ "${PROMPTWORLD_COPY_LOGIN:-}" = 1 ]; then
    # Claude Code renews a login where it is used, which can sign this machine out: so only when it is asked for
    local creds; creds="$(mktemp -d)"
    if ! cp "$HOME/.claude/.credentials.json" "$creds/.credentials.json"; then rm -rf "$creds"; return 1; fi
    if ! docker cp "$creds" "$NAME:/creds"; then rm -rf "$creds"; echo "[boot] the login could not be brought in" >&2; return 1; fi
    rm -rf "$creds"
  fi
  docker start "$NAME" >/dev/null
  if [ -z "${MINIMAX_API_KEY:-}${PROMPTWORLD_TOKEN:-}" ] && [ "${PROMPTWORLD_COPY_LOGIN:-}" != 1 ]; then
    echo "[boot] no provider's key was given: sign in once in the page's terminal with: claude auth login"
  fi
  wait_up
  echo "[boot] open: $(url)"
}

# ask <method> <path> [json] — a request from inside the container, with its key
ask() {
  docker exec -e M="$1" -e P="$2" -e B="${3:-}" "$NAME" sh -c \
    'curl -sf -X "$M" -H "X-PromptWorld-Key: $PROMPTWORLD_KEY" -H "content-type: application/json" ${B:+-d "$B"} "localhost:3858$P"'
}

wait_up() {
  local _
  for _ in $(seq 1 90); do
    if ask GET /api/health >/dev/null 2>&1; then return 0; fi
    sleep 2
  done
  echo "the server did not come up; its last words:" >&2
  docker logs --tail 60 "$NAME" >&2
  return 1
}

try() {
  local failed=0 answer
  wait_up
  check() { if [ "$2" = yes ]; then echo "PASS  $1"; else echo "FAIL  $1"; failed=1; fi; }
  has() { case "$1" in *"$2"*) echo yes ;; *) echo no ;; esac; }
  answer="$(ask GET / || true)";            check "the page is served" "$(has "$answer" '<div id="root">')"
  answer="$(ask GET /api/agents || true)";  check "its agents are there" "$(has "$answer" '"alias":"ceo"')"
  answer="$(docker exec "$NAME" curl -s -o /dev/null -w '%{http_code}' localhost:3858/api/health)"
  check "without the key it is refused" "$(has "$answer" 401)"
  answer="$(ask POST /api/chat '{"message":"Reply with exactly the token DOCKERPONG and nothing else."}' || true)"
  check "the lead answers a turn" "$(has "$answer" DOCKERPONG)"
  ask POST /api/chat '{"message":"Use your Task tool to hand this to your lead:skill-specialist subagent: work ONLY in promptgym/skill/, and write a file PROBE.txt there that holds exactly HANDED-ON. Then say what it did."}' >/dev/null || true
  answer="$(docker exec "$NAME" cat /instance/promptgym/skill/PROBE.txt 2>/dev/null || true)"
  check "the lead hands a piece of work to a wizard, which leaves it in its folder" "$(has "$answer" HANDED-ON)"
  docker exec "$NAME" rm -f /instance/promptgym/skill/PROBE.txt
  return "$failed"
}

case "${1:-}" in
  stage) stage "${2:?name an empty folder}" ;;
  build) build ;;
  boot)  boot ;;
  test)  try ;;
  url)   url ;;
  stop)  docker rm -f "$NAME" >/dev/null && echo "[stop] $NAME" ;;
  *)     sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
