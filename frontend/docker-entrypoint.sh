#!/bin/sh
set -e

# Render nginx.conf with the cluster service names at pod startup.
BACKEND_HOST="${BACKEND_HOST:-student-survey-backend-service}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
AGENT_HOST="${AGENT_HOST:-student-survey-agent-service}"
AGENT_PORT="${AGENT_PORT:-8100}"

sed -e "s|BACKEND_HOST|${BACKEND_HOST}|g" \
    -e "s|BACKEND_PORT|${BACKEND_PORT}|g" \
    -e "s|AGENT_HOST|${AGENT_HOST}|g" \
    -e "s|AGENT_PORT|${AGENT_PORT}|g" \
    /etc/nginx/templates/default.conf.template \
    > /etc/nginx/conf.d/default.conf

exec nginx -g 'daemon off;'
