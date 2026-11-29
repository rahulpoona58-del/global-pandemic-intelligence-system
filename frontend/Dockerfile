FROM node:18-alpine

WORKDIR /app

# Enable high-speed package installations
ENV NODE_ENV=production

# Optional build-time API URL (leave empty when serving behind Nginx /api proxy)
ARG NEXT_PUBLIC_API_URL=""
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}

# Copy package configurations
COPY package.json package-lock.json* ./

# Install standard dependencies
RUN npm install --include=dev --legacy-peer-deps

# Copy active components and codebase
COPY . .

# Disable Next.js telemetry
ENV NEXT_TELEMETRY_DISABLED=1

# Compile production-ready Next.js application
RUN npm run build

# Expose Next.js server port
EXPOSE 3000

# Start compiled next application
CMD ["npm", "run", "start"]
