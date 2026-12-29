FROM nginx:1.31

RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

COPY nginx.conf /etc/nginx/nginx.conf
COPY conf.d/default.conf /etc/nginx/conf.d/default.conf

ARG API_PORT=8000
RUN sed -i "s/__API_PORT__/${API_PORT}/" /etc/nginx/nginx.conf

# Compose passes these from the same .env values the api reads, so the limits match.
ARG REQUEST_TIMEOUT=120
ARG MAX_UPLOAD_MB=20

# Per-IP flood limits. Keep them above the app's own per-key limits.
ARG EDGE_RATE_GENERAL=20
ARG EDGE_BURST_GENERAL=40
ARG EDGE_RATE_UPLOAD=30
ARG EDGE_BURST_UPLOAD=10

RUN sed -i "s/__REQUEST_TIMEOUT__/${REQUEST_TIMEOUT}/g" /etc/nginx/nginx.conf /etc/nginx/conf.d/default.conf && \
    sed -i "s/__MAX_UPLOAD_MB__/${MAX_UPLOAD_MB}/g" /etc/nginx/nginx.conf && \
    sed -i "s/__EDGE_RATE_GENERAL__/${EDGE_RATE_GENERAL}/g;s/__EDGE_RATE_UPLOAD__/${EDGE_RATE_UPLOAD}/g" /etc/nginx/nginx.conf && \
    sed -i "s/__EDGE_BURST_GENERAL__/${EDGE_BURST_GENERAL}/g;s/__EDGE_BURST_UPLOAD__/${EDGE_BURST_UPLOAD}/g" /etc/nginx/conf.d/default.conf && \
    ! grep -rn '__[A-Z_]*__' /etc/nginx/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80 443
