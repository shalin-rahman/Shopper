FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY docker-nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/shopper-web/browser /usr/share/nginx/html
# nginx as its own user (101): the pid file goes to /tmp and only the cache is writable.
RUN sed -i -e '/^user /d' -e 's,^pid .*,pid /tmp/nginx.pid;,' /etc/nginx/nginx.conf \
    && chown -R nginx:nginx /var/cache/nginx
USER 101
EXPOSE 8080
