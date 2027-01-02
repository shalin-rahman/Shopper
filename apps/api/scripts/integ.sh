# All integration tests in nine parts at once, about 4.5 minutes. Usage: bash apps/api/scripts/integ.sh  (or: integ.sh test_a.py test_b.py)
# Each part has its own throwaway Postgres in RAM (scratch DB shopper_verify). Logs: the folder printed at the end.
export MSYS_NO_PATHCONV=1
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && { pwd -W 2>/dev/null || pwd; })
S=$(mktemp -d); MIG=$(basename "$(ls "$ROOT"/database/migrations/[0-9]*.sql | sort | tail -1)")
cd "$ROOT/apps/api"
part() { # n filter files...
  local n=$1 k=$2; shift 2; local db=integ-db$n net=integ-net$n
  docker rm -fv $db >/dev/null 2>&1; docker network create $net >/dev/null 2>&1
  docker run -d --name $db --network $net --tmpfs /var/lib/postgresql/data -e POSTGRES_PASSWORD=pw -e POSTGRES_DB=shopper_verify \
    -v "$ROOT/database/init:/docker-entrypoint-initdb.d:ro" -v "$ROOT/database/migrations:/migrations:ro" \
    postgres:16-alpine -c fsync=off >/dev/null
  for i in $(seq 90); do docker exec $db psql -h 127.0.0.1 -U postgres -d shopper_verify -c 'select 1' >/dev/null 2>&1 && break; sleep 1; done
  docker exec $db psql -h 127.0.0.1 -U postgres -d shopper_verify -v ON_ERROR_STOP=1 -q -c "CREATE ROLE shopper_verify_app LOGIN PASSWORD 'pw' NOSUPERUSER NOBYPASSRLS IN ROLE shopper_app" > $S/db$n.log 2>&1
  # the new migration a second time: it must be safe to rerun
  docker exec $db psql -h 127.0.0.1 -U postgres -d shopper_verify -v ON_ERROR_STOP=1 -q -f /migrations/$MIG >> $S/db$n.log 2>&1 || echo "FAILED: $MIG a second time" >> $S/db$n.log
  docker run --rm --network $net -v "$ROOT:/w" -w /w/apps/api -e PYTHONDONTWRITEBYTECODE=1 -e INTEGRATION_TEST=1 -e REDIS_URL= \
    -e JWT_SECRET_KEY=scratch-only-key-scratch-only-key-0123 -e MIGRATE_DATABASE_URL=postgresql://postgres:pw@$db:5432/shopper_verify \
    -e DATABASE_URL=postgresql://shopper_verify_app:pw@$db:5432/shopper_verify --entrypoint python shopper-u1-api \
    -m pytest -q -p no:cacheprovider --durations=3 -k "$k" "$@" > $S/int$n.log 2>&1
  docker rm -fv $db >/dev/null; docker network rm $net >/dev/null
}
if [ $# -gt 0 ]; then G=(); for f in "$@"; do b=$(basename "$f" .py); G+=("${b#test_}"); done; else
G=("rls_isolation isolation own_database billing tenant_fks sale_integrity staff_access opening_balances"
"role_matrix|cashier or manager" "role_matrix|not (cashier or manager)" "repeated_requests public_and_lifecycle" "check_books books"
"party_credit party_tax rounding product_packs commerce_flows")
rest=(); i=0; for f in tests/integration/test_*.py; do b=$(basename $f .py); b=${b#test_}; [[ " ${G[*]} " == *[" "]"$b"[" |"]* ]] || { rest[i % 3]+="$b "; i=$((i + 1)); }; done
G+=("${rest[@]}"); fi
for n in "${!G[@]}"; do P=(); g=${G[$n]}; k=; [[ $g == *"|"* ]] && k=${g#*|}; for b in ${g%%|*}; do P+=(tests/integration/test_$b.py); done; part $n "$k" "${P[@]}" & done; wait
for n in "${!G[@]}"; do echo "== part $n"; grep -i "error\|failed" $S/db$n.log; grep -E "^(FAILED|ERROR)|^E  " $S/int$n.log | cut -c1-300 | head -20; tail -1 $S/int$n.log; done
echo "logs: $S"
