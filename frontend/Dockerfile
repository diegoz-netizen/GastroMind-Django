# Panel de Catálogo y costos: compila con Vite y lo sirve nginx (despliegue con docker-compose.prod.yml del repo de Spring)
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
# Se fijan al compilar (las ve el navegador). En AWS todo va por el mismo dominio: vacías = mismo origen
ARG VITE_BASE=/catalogo/
ARG VITE_API_URL=
ARG VITE_DJANGO_URL=
ARG VITE_OPERACION_URL=/
ENV VITE_BASE=$VITE_BASE VITE_API_URL=$VITE_API_URL VITE_DJANGO_URL=$VITE_DJANGO_URL VITE_OPERACION_URL=$VITE_OPERACION_URL
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
