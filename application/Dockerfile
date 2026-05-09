# Multi-stage Dockerfile for Wellness Pledge Frontend

FROM node:20-alpine AS base

WORKDIR /app


FROM base AS deps

# Copy dependency files
COPY application/package.json application/package-lock.json ./

# Install dependencies
RUN npm ci


FROM base AS builder

# Copy dependencies from deps stage
COPY --from=deps /app/node_modules ./node_modules

# Copy application source
COPY application/ ./

# Set build-time environment variables with defaults
ARG NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/v1
ARG NEXT_PUBLIC_WHOOP_API_MODE=production
ARG NEXT_PUBLIC_WHOOP_MOCK_URL=http://localhost:8001

ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL \
    NEXT_PUBLIC_WHOOP_API_MODE=$NEXT_PUBLIC_WHOOP_API_MODE \
    NEXT_PUBLIC_WHOOP_MOCK_URL=$NEXT_PUBLIC_WHOOP_MOCK_URL

# Build the application
RUN npm run build


FROM base AS runtime

ENV NODE_ENV=production

# Create non-root user
RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

# Copy built assets from builder
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

# Expose port
EXPOSE 3000

ENV PORT=3000 \
    HOSTNAME="0.0.0.0"

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost:3000/ || exit 1

# Run the application
CMD ["node", "server.js"]
