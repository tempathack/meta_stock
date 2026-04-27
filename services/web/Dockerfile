# syntax=docker/dockerfile:1.6
FROM node:20-alpine AS build
WORKDIR /app

ARG VITE_GRAPHQL_HTTP_URL=/graphql
ARG VITE_GRAPHQL_WS_URL=/graphql
ENV VITE_GRAPHQL_HTTP_URL=$VITE_GRAPHQL_HTTP_URL \
    VITE_GRAPHQL_WS_URL=$VITE_GRAPHQL_WS_URL

COPY package.json package-lock.json ./
RUN npm ci

COPY tsconfig.json tsconfig.node.json vite.config.ts index.html ./
COPY src ./src

RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=10 \
  CMD wget -qO- http://localhost/ >/dev/null || exit 1
