FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
# cache di npm tra una build e l'altra: se cambia package-lock.json scarica solo i pacchetti nuovi
RUN --mount=type=cache,target=/root/.npm npm ci --prefer-offline --no-audit --no-fund
COPY . .
# build di produzione: API reale (VITE_USE_MOCK non impostato)
RUN npx vite build

FROM nginx:1.27-alpine
ENV RAG_UPSTREAM=backend:8000
COPY nginx.conf /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
