# The -fat image has luarocks, which lua-resty-auto-ssl comes from (opm does not have it).
FROM openresty/openresty:1.25.3.1-3-alpine-fat

RUN apk add --no-cache openssl curl bash bind-tools

# A failed install fails the build: without it the gateway serves only the self-signed certificate.
# By direct address: LuaJIT cannot load the whole luarocks.org index.
RUN for rock in pintsized/lua-resty-http-0.17.1-0 gui/shell-games-1.1.0-1 gui/lua-resty-auto-ssl-0.13.1-1; do \
        /usr/local/openresty/luajit/bin/luarocks install --deps-mode=none "https://luarocks.org/manifests/$rock.src.rock" || exit 1; \
    done

# Fallback self-signed cert (always needed for HTTPS listener to start)
RUN openssl req -new -newkey rsa:2048 -days 3650 -nodes -x509 \
    -subj "/CN=openresty-fallback.local" \
    -keyout /etc/ssl/resty-auto-ssl-fallback.key \
    -out /etc/ssl/resty-auto-ssl-fallback.crt

# Create storage dir for auto-ssl
RUN mkdir -p /var/openresty-auto-ssl && chown nobody:nobody /var/openresty-auto-ssl

COPY nginx.conf /usr/local/openresty/nginx/conf/nginx.conf.template
COPY start.sh /usr/local/bin/start.sh
RUN sh /usr/local/bin/start.sh fill
COPY lua/ /usr/local/openresty/nginx/lua/

EXPOSE 80 443

CMD ["/bin/sh", "/usr/local/bin/start.sh"]
