#!/bin/sh
# Fills the request limits into the gateway's configuration and starts it.
# "start.sh fill" only writes the configuration: the image is built with the default limits.
set -eu
conf=/usr/local/openresty/nginx/conf

# rate NAME DEFAULT: the variable's value, a whole number above 0; unset or empty gives the default.
rate() {
    eval "value=\${$1:-$2}"
    case "$value" in
        *[!0-9]*) ;;
        *[1-9]*) echo "$value"; return ;;
    esac
    echo "$1 must be a whole number above 0, not '$value'" >&2
    return 1
}

api=$(rate API_RATE_PER_SECOND 30)
login=$(rate LOGIN_RATE_PER_MINUTE 10)
sed -e "s/__API_RATE__/$api/" -e "s/__LOGIN_RATE__/$login/" "$conf/nginx.conf.template" > "$conf/nginx.conf"
[ "${1:-}" = fill ] || exec /usr/local/openresty/bin/openresty -g 'daemon off;'
