FROM node:24-alpine AS build
WORKDIR /build
COPY package*.json .
RUN npm ci --no-audit --no-fund
COPY index.html tsconfig*.json vite.config.ts postcss.config.js tailwind.config.js ./
COPY src src
RUN npm run build
FROM nginx:1.28-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /build/dist /usr/share/nginx/html
EXPOSE 8080
