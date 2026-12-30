#!/bin/bash
# Restores the newest backup to a throwaway database on the same server and compares the rows of
# each table with the counts taken during the backup. The real databases are not touched.
# Usage: restore-check.sh [<db> ...]   (default: every database that has a backup)
set -uo pipefail

dir=${BACKUP_DIR:-/backups}
copy=restore_check_$(date +%s)_$$
found=$(mktemp)
trap 'dropdb --if-exists "$copy" 2>/dev/null; rm -f "$found"' EXIT

log() { echo "$(date '+%F %T') $*"; }
error() { log "ERROR: $*" >&2; }

restore() {
    local file
    file=$(ls "$dir/$1"/daily/*.dump "$dir/$1"/daily/*.dump.gpg 2>/dev/null | sort | tail -1)
    [ -n "$file" ] || { error "$1: no backup"; return 1; }
    createdb -T template0 "$copy" || { error "$1: cannot create a throwaway database"; return 1; }
    # An encrypted dump is never written out in the clear.
    backup.sh open "$file" | pg_restore --exit-on-error -d "$copy" || { error "$1: $file cannot be restored"; return 1; }
    backup.sh counts "$copy" >"$found" || { error "$1: cannot count the restored rows"; return 1; }
    local counted=${file%.gpg}
    diff "${counted%.dump}.counts" "$found" ||
        { error "$1: rows differ from $file (< backup, > restored)"; return 1; }
    log "$1: ok, $(wc -l <"$found") tables, $(awk -F'|' '{ n += $2 } END { print n }' "$found") rows from $file"
}

[ $# -gt 0 ] || set -- $(ls "$dir")
[ $# -gt 0 ] || { error "no backups in $dir"; exit 1; }
failed=0
for db in "$@"; do
    restore "$db" || failed=1
    dropdb --if-exists "$copy" 2>/dev/null || { error "$copy could not be dropped"; failed=1; }
done
exit $failed
