# Docker Instructions

This document provides instructions for running the Browser Automation Service using Docker.

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+

## Quick Start

### 1. Build and Run with Docker Compose

```bash
# Build the image and start the service
docker-compose up --build

# Or run in detached mode
docker-compose up -d --build
```

The service will be available at `http://localhost:8030`

### 2. Check Service Health

```bash
curl http://localhost:8030/api/v1/health
```

### 3. View Logs

```bash
# Follow logs
docker-compose logs -f

# View last 100 lines
docker-compose logs --tail=100
```

### 4. Stop the Service

```bash
docker-compose down
```

## Configuration

### Environment Variables

You can configure the service by editing the `docker-compose.yml` file or by creating a `.env` file:

```env
# Server Configuration
HOST=0.0.0.0
PORT=8000

# Debug Configuration
DEBUG_MODE=false

# Browser Configuration
MAX_CONCURRENT_BROWSERS=4
PAGE_LOAD_TIMEOUT=30000
MAX_RETRIES=3
BROWSER_HEADLESS=true

# Queue Configuration
QUEUE_MAX_SIZE=500
QUEUE_WORKERS=4

# Backend Configuration
BACKEND_BASE_URL=http://host.docker.internal:8010

# Logging
LOG_LEVEL=INFO
```

### Port Mapping

By default, the service runs on port 8000 inside the container and is mapped to port 8030 on the host.

To change the host port, edit `docker-compose.yml`:

```yaml
ports:
  - "YOUR_PORT:8000"
```

### Resource Limits

The default configuration limits resources to:
- **CPU**: 4 cores max, 2 cores reserved
- **Memory**: 4GB max, 2GB reserved

Adjust in `docker-compose.yml` under `deploy.resources`.

## Build Only Docker Image

```bash
# Build the image
docker build -t browser-automation-service .

# Run manually
docker run -d \
  -p 8030:8000 \
  -e QUEUE_MAX_SIZE=500 \
  -e DEBUG_MODE=false \
  --name browser-service \
  browser-automation-service
```

## Debugging

### Enable Debug Mode

Edit `docker-compose.yml`:

```yaml
environment:
  - DEBUG_MODE=true
  - LOG_LEVEL=DEBUG
```

### Access Screenshots

Screenshots are mounted to `./files/debug/screenshots` on your host machine.

### Execute Commands in Container

```bash
# Access shell
docker-compose exec browser-service bash

# Check Python version
docker-compose exec browser-service python --version

# Check installed packages
docker-compose exec browser-service pip list
```

## Testing

Run tests against the containerized service:

```bash
# Make sure service is running
docker-compose up -d

# Run tests from host
cd tests
python test_queue_complete.py
```

## Troubleshooting

### Container won't start
- Check logs: `docker-compose logs`
- Verify port 8030 is available: `netstat -an | grep 8030`

### Health check failing
- Check if service is responding: `curl http://localhost:8030/api/v1/health`
- View detailed logs: `docker-compose logs browser-service`

### Out of memory
- Increase memory limits in `docker-compose.yml`
- Reduce `MAX_CONCURRENT_BROWSERS` and `QUEUE_WORKERS`

### Browser issues
- Ensure you're using headless mode in Docker
- Check if all Playwright dependencies are installed (they should be in Dockerfile)

## Production Deployment

For production:

1. **Use specific image tags**:
   ```bash
   docker build -t browser-automation-service:1.0.0 .
   ```

2. **Use secrets for sensitive data**:
   - Store API keys and credentials in Docker secrets
   - Don't commit `.env` files

3. **Set up monitoring**:
   - Use health checks
   - Monitor container metrics
   - Set up log aggregation

4. **Use orchestration**:
   - Consider Kubernetes for scalability
   - Use Docker Swarm for simpler setups

## Cleanup

Remove everything:

```bash
# Stop and remove containers, networks
docker-compose down

# Also remove volumes
docker-compose down -v

# Remove images
docker rmi browser-automation-service
```
