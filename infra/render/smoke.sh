#!/bin/bash
# Runs the Render image against a throwaway PostgreSQL whose owner has the rights
# of Neon's owner (no superuser). Usage: infra/render/smoke.sh <image> [postgres image]
set -euo pipefail

image=$1
postgres=${2:-postgres:16-alpine}
id=shopper-smoke-$$
host=smokeshop.shop.example
trap 'docker rm -f $id-app $id-db >/dev/null 2>&1; docker network rm $id >/dev/null 2>&1' EXIT

fail() { echo "FAILED: $1"; docker logs --tail 40 $id-app; exit 1; }

settings=(
    -e OWNER_DATABASE_URL="postgresql://neondb_owner:scratch@$id-db:5432/shopper?channel_binding=prefer"
    -e SHOPPER_APP_PASSWORD='app+/pass=' -e SHOPPER_MIGRATE_PASSWORD='migrate+/pass='
    -e JWT_SECRET_KEY=smoke-only-key-0123456789-0123456789
    -e SUPERUSER_USERNAME=smoke-owner
    -e SUPERUSER_PASSWORD_HASH='$2b$10$xaPEeH6guWGeeDGrmAuI.uPHNMnQh040RxRNT7TUF0No2zhlrMTLq'
    -e PLATFORM_ROOT_DOMAIN=shop.example -e REDIS_URL=
)

# start_app [-e NAME=value ...]
start_app() {
    docker run -d --name $id-app --network $id -p 127.0.0.1::10000 "${settings[@]}" "$@" "$image" >/dev/null
    base=http://$(docker port $id-app 10000/tcp | head -1)
    for _ in $(seq 60); do
        curl -fs -o /dev/null "$base/healthz" && return
        sleep 1
    done
    fail "the app did not start"
}

docker network create $id >/dev/null
docker run -d --name $id-db --network $id -e POSTGRES_PASSWORD=scratch "$postgres" >/dev/null
for _ in $(seq 60); do docker exec $id-db pg_isready -q -h localhost && break; sleep 1; done
docker exec $id-db psql -q -v ON_ERROR_STOP=1 -U postgres \
    -c "CREATE ROLE neondb_owner LOGIN PASSWORD 'scratch' CREATEDB CREATEROLE BYPASSRLS REPLICATION" \
    -c "CREATE DATABASE shopper OWNER neondb_owner"

start_app
# No process of the container runs as root, and it cannot change its own code.
[ -z "$(docker exec $id-app sh -c 'grep -l "^Uid:[[:space:]]*0[[:space:]]" /proc/[0-9]*/status' 2>/dev/null)" ] \
    || fail "a process runs as root"
docker exec $id-app sh -c 'touch /srv/apps/api/x /srv/web/x /srv/render/x' 2>/dev/null && fail "the code can be changed"
curl -fs -H "Host: $host" "$base/" | grep -q '<app-root' || fail "web app"
curl -fs -H "Host: $host" "$base/api/health" | grep -q '"database":"up"' || fail "API health"
curl -fs -H "Host: $host" -H 'Content-Type: application/json' "$base/api/v1/register" -o /dev/null \
    -d '{"subdomain":"smokeshop","company_name_en":"Smoke","company_name_bn":"Smoke","admin_username":"boss","admin_password":"smoke-pass-1","terms_version":"2026-12-28"}' \
    || fail "register a shop"
# The Content-Security-Policy blocks scripts written in the page itself.
curl -fs -H "Host: $host" "$base/" | grep -Eq 'onload=|<script>' && fail "inline script in the page"
# The security headers are on every kind of answer: page, text, built file, API, error.
built=$(curl -fs -H "Host: $host" "$base/" | grep -o 'main-[A-Z0-9]*\.js' | head -1)
for path in / /assets/i18n/en.json "/$built" /api/health /api/docs /assets/none; do
    headers=$(curl -s -o /dev/null -D - -H "Host: $host" "$base$path")
    for name in Content-Security-Policy Strict-Transport-Security X-Frame-Options X-Content-Type-Options Referrer-Policy; do
        grep -qi "^$name: " <<<"$headers" || fail "no $name on $path"
    done
done
for path in /api/docs /api/redoc /api/openapi.json; do
    [ "$(curl -s -o /dev/null -w '%{http_code}' -H "Host: $host" "$base$path")" = 404 ] || fail "$path is open"
done
login() {
    curl -s -o /dev/null -w '%{http_code}' -H "Host: $1" -H 'Content-Type: application/json' \
        "$base/api/v1/tenant/auth/login" -d '{"username":"boss","password":"smoke-pass-1"}'
}
[ "$(login $host)" = 200 ] || fail "sign in"
curl -fs -H "Host: $host" -H 'Content-Type: application/json' "$base/api/v1/admin/login" -o /dev/null \
    -d '{"username":"smoke-owner","password":"smoke-owner-pass"}' || fail "platform owner sign in"
[ "$(login demo.shop.example)" = 401 ] || fail "another shop must refuse this account"

# The gateway names no version and refuses a body over 2 MB.
curl -sI -H "Host: $host" "$base/" | grep -Eqi '^server:.*[0-9]' && fail "a version header"
big=$(head -c 2200000 /dev/zero | curl -s -o /dev/null -w '%{http_code}' -H "Host: $host" \
    -H 'Content-Type: application/json' --data-binary @- "$base/api/v1/tenant/auth/login")
[ "$big" = 413 ] || fail "a body over 2 MB was not refused ($big)"
# A signed link's signature reaches no log, neither in the address nor as the referring page.
for path in /checkout/1 /api/v1/storefront/checkout/1 /api/v1/tenant/payments/ipn/sslcommerz; do
    curl -s -o /dev/null -H "Host: $host" -e "http://$host/checkout/1?t=smoke-signature" "$base$path?t=smoke-signature&e=1"
done
curl -s -o /dev/null -H "Host: $host" -e "http://$host/checkout/1?t=smoke-signature" "$base/favicon.ico"
sleep 1
logs=$(docker logs $id-app 2>&1)
grep -q '/api/v1/storefront/checkout/1 ' <<<"$logs" || fail "the checkout request is not in the log"
grep -q smoke-signature <<<"$logs" && fail "a signature is in the log"

# A limit that is not a whole number above 0 stops the start and is named.
refused=$(docker run --rm --network $id "${settings[@]}" -e LOGIN_RATE_PER_MINUTE=ten "$image" 2>&1) && fail "a bad limit started"
grep -q LOGIN_RATE_PER_MINUTE <<<"$refused" || fail "the bad limit is not named"

# A second start must change nothing, and the shop must still be there.
docker rm -f $id-app >/dev/null
start_app -e LOGIN_RATE_PER_MINUTE=1
docker logs $id-app 2>&1 | grep -q '^apply ' && fail "migrations ran twice"
[ "$(login $host)" = 200 ] || fail "sign in after a restart"
# The sign-in limit is the set one: a burst of 5, then 429.
for _ in $(seq 6); do last=$(login $host); done
[ "$last" = 429 ] || fail "the set sign-in limit does not hold ($last)"
# An address the visitor claims does not give a new limit.
forged=$(curl -s -o /dev/null -w '%{http_code}' -H "Host: $host" -H 'X-Real-IP: 203.0.113.9' \
    -H 'X-Forwarded-For: 203.0.113.9' -H 'Content-Type: application/json' "$base/api/v1/tenant/auth/login" \
    -d '{"username":"boss","password":"smoke-pass-1"}')
[ "$forged" = 429 ] || fail "a forged address header changed the limit key ($forged)"
docker stop -t 25 $id-app >/dev/null
[ "$(docker inspect -f '{{.State.ExitCode}}' $id-app)" = 0 ] || fail "clean stop"
echo "Render image: ok"
