FROM node:20 AS build
WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# Build-time env vars: make the React app use same-origin proxy paths
ENV REACT_APP_API_URL=/api
ENV REACT_APP_AGENT_URL=
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/build /usr/share/nginx/html

# Template gets rendered at container start so that service names can
# be overridden via env (K8s sets BACKEND_HOST / AGENT_HOST).
COPY nginx.conf /etc/nginx/templates/default.conf.template
RUN rm -f /etc/nginx/conf.d/default.conf

COPY docker-entrypoint.sh /docker-entrypoint.d/99-render-conf.sh
RUN chmod +x /docker-entrypoint.d/99-render-conf.sh

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
