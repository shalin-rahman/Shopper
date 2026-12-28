FROM alpine:3.22
# The client's major version must not be older than the server's (postgres:16-alpine).
RUN apk add --no-cache bash gnupg postgresql16-client rclone tzdata \
    && adduser -D backup \
    && install -d -o backup -g backup -m 700 /backups
COPY backup.sh restore-check.sh /usr/local/bin/
RUN chmod 755 /usr/local/bin/*.sh
ENV TZ=Asia/Dhaka
USER backup
CMD ["backup.sh", "loop"]
