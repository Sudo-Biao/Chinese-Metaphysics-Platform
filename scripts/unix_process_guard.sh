#!/usr/bin/env bash
# Sourced functions only. Never signal a process solely because a PID file exists.
process_start_stamp() {
  local process_id=$1 stamp
  [[ "$process_id" =~ ^[1-9][0-9]*$ ]] || return 1
  stamp=$(LC_ALL=C ps -p "$process_id" -o lstart= 2>/dev/null) || return 1
  stamp=$(printf '%s' "$stamp" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
  [[ -n "$stamp" ]] || return 1
  printf '%s' "$stamp"
}

save_owned_process() {
  local process_id=$1 record=$2 workspace=$3 stamp
  stamp=$(process_start_stamp "$process_id") || return 1
  (umask 077; printf '%s\n%s\n%s\n' "$process_id" "$stamp" "$workspace" > "$record")
}

stop_owned_process() {
  local record=$1 workspace=$2 process_id recorded_start recorded_workspace current_start
  [[ -f "$record" ]] || return 0
  if ! { IFS= read -r process_id; IFS= read -r recorded_start; IFS= read -r recorded_workspace; } < "$record"; then
    printf 'Refusing incomplete process record: %s\n' "$record" >&2
    return 1
  fi
  if [[ ! "$process_id" =~ ^[1-9][0-9]*$ || "$workspace" != "$recorded_workspace" || -z "$recorded_start" ]]; then
    printf 'Refusing unowned process record: %s\n' "$record" >&2
    return 1
  fi
  current_start=$(process_start_stamp "$process_id") || {
    printf 'Cannot verify PID %s; inspect the original terminal and record %s. No signal sent.\n' "$process_id" "$record" >&2
    return 1
  }
  if [[ "$current_start" != "$recorded_start" ]]; then
    printf 'Refusing reused PID %s; start time differs.\n' "$process_id" >&2
    return 1
  fi
  kill -TERM "$process_id" || return 1
  # A matching record belongs to this launcher. Remove only that record,
  # never legacy global PID files, directories or another project's logs.
  rm -f -- "$record"
}
