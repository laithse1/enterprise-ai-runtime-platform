FROM node:22-alpine AS build

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src
COPY public ./public

ARG VITE_GATEWAY_URL=http://localhost:8000
ARG VITE_RAG_RUNTIME_URL=http://localhost:8010
ENV VITE_GATEWAY_URL=$VITE_GATEWAY_URL
ENV VITE_RAG_RUNTIME_URL=$VITE_RAG_RUNTIME_URL

RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
