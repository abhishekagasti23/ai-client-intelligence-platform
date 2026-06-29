# ============================================================
# AI Client Intelligence Platform — Frontend Dockerfile
# ============================================================
# Multi-stage build:
# 1. builder: install deps and build the Vite app
# 2. runtime: serve with Nginx
# ============================================================

FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files first for Docker layer caching
COPY package.json package-lock.json ./

RUN npm ci --silent

# Copy source and build
COPY . .

ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

RUN npm run build

# ── Runtime: Serve with Nginx ──────────────────────────────────────────────
FROM nginx:1.25-alpine AS runtime

# Copy built files
COPY --from=builder /app/dist /usr/share/nginx/html

# SPA routing: all non-file requests → index.html
COPY <<'NGINXEOF' /etc/nginx/conf.d/default.conf
server {
    listen 3000;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # Cache static assets
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # No cache for index.html
    location = /index.html {
        add_header Cache-Control "no-cache, no-store, must-revalidate";
    }
}
NGINXEOF

EXPOSE 3000

CMD ["nginx", "-g", "daemon off;"]
