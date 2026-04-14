FROM nginx:alpine

WORKDIR /usr/share/nginx/html

# Serve both public and admin static pages.
COPY web/ ./
COPY admin/ ./admin/

# Configure Nginx to listen on 3000.
RUN printf "server {\n  listen 3000;\n  server_name _;\n  root /usr/share/nginx/html;\n  index index.html;\n  location / {\n    try_files $uri $uri/ /index.html;\n  }\n}\n" > /etc/nginx/conf.d/default.conf

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD wget -qO- http://127.0.0.1:3000/index.html > /dev/null || exit 1

CMD ["nginx", "-g", "daemon off;"]

