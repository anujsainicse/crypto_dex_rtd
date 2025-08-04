# Deployment Guide

This guide covers deploying the DEX Price Fetcher to various environments and platforms.

## Prerequisites

- Python 3.8+
- Node.js 16+
- The Graph API key
- Git

## Local Development Deployment

### Quick Start

1. **Clone and setup**:
   ```bash
   git clone <repository>
   cd dex_fetcher
   ```

2. **Backend setup**:
   ```bash
   pip install -r requirements.txt
   python main.py
   ```

3. **Frontend setup** (new terminal):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

4. **Access**:
   - Backend: http://localhost:8000
   - Frontend: http://localhost:5173

## Production Deployment

### Option 1: Traditional VPS/Server

#### Backend Deployment

1. **Server setup**:
   ```bash
   # Update system
   sudo apt update && sudo apt upgrade -y
   
   # Install Python 3.8+
   sudo apt install python3 python3-pip python3-venv -y
   
   # Install Node.js
   curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
   sudo apt-get install -y nodejs
   ```

2. **Application setup**:
   ```bash
   # Clone repository
   git clone <repository>
   cd dex_fetcher
   
   # Create virtual environment
   python3 -m venv venv
   source venv/bin/activate
   
   # Install dependencies
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   # Create environment file
   cat > .env << EOF
   GRAPH_API_KEY=your_api_key_here
   BASE_ETH_PRICE=3765.0
   PORT=8000
   HOST=0.0.0.0
   EOF
   ```

4. **Update main.py for production**:
   ```python
   import os
   from dotenv import load_dotenv
   
   load_dotenv()
   
   GRAPH_API_KEY = os.getenv("GRAPH_API_KEY")
   BASE_ETH_PRICE = float(os.getenv("BASE_ETH_PRICE", 3765.0))
   
   # Production CORS
   app.add_middleware(
       CORSMiddleware,
       allow_origins=["https://yourdomain.com"],
       allow_credentials=True,
       allow_methods=["GET"],
       allow_headers=["*"],
   )
   
   if __name__ == "__main__":
       import uvicorn
       uvicorn.run(
           app, 
           host=os.getenv("HOST", "0.0.0.0"),
           port=int(os.getenv("PORT", 8000)),
           workers=4
       )
   ```

5. **Install additional dependencies**:
   ```bash
   pip install python-dotenv gunicorn
   ```

6. **Create systemd service**:
   ```bash
   sudo cat > /etc/systemd/system/dex-fetcher.service << EOF
   [Unit]
   Description=DEX Price Fetcher API
   After=network.target
   
   [Service]
   Type=exec
   User=www-data
   Group=www-data
   WorkingDirectory=/path/to/dex_fetcher
   Environment=PATH=/path/to/dex_fetcher/venv/bin
   ExecStart=/path/to/dex_fetcher/venv/bin/gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
   Restart=always
   
   [Install]
   WantedBy=multi-user.target
   EOF
   
   sudo systemctl daemon-reload
   sudo systemctl enable dex-fetcher
   sudo systemctl start dex-fetcher
   ```

#### Frontend Deployment

1. **Build for production**:
   ```bash
   cd frontend
   npm install
   npm run build
   ```

2. **Nginx configuration**:
   ```bash
   sudo apt install nginx -y
   
   sudo cat > /etc/nginx/sites-available/dex-fetcher << EOF
   server {
       listen 80;
       server_name yourdomain.com;
       
       # Frontend
       location / {
           root /path/to/dex_fetcher/frontend/dist;
           index index.html;
           try_files \$uri \$uri/ /index.html;
       }
       
       # Backend API
       location /api/ {
           proxy_pass http://127.0.0.1:8000/;
           proxy_set_header Host \$host;
           proxy_set_header X-Real-IP \$remote_addr;
           proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto \$scheme;
       }
   }
   EOF
   
   sudo ln -s /etc/nginx/sites-available/dex-fetcher /etc/nginx/sites-enabled/
   sudo nginx -t
   sudo systemctl restart nginx
   ```

3. **SSL with Let's Encrypt**:
   ```bash
   sudo apt install certbot python3-certbot-nginx -y
   sudo certbot --nginx -d yourdomain.com
   ```

### Option 2: Docker Deployment

#### Create Dockerfile for Backend

```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### Create Dockerfile for Frontend

```dockerfile
# frontend/Dockerfile
FROM node:18-alpine as build

WORKDIR /app
COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
```

#### Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      - GRAPH_API_KEY=${GRAPH_API_KEY}
    volumes:
      - ./pooladdress.txt:/app/pooladdress.txt
    restart: unless-stopped

  frontend:
    build: ./frontend
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - frontend
      - backend
    restart: unless-stopped
```

#### Deploy with Docker

```bash
# Create .env file
echo "GRAPH_API_KEY=your_api_key" > .env

# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Update deployment
docker-compose pull
docker-compose up -d --build
```

### Option 3: Cloud Platform Deployment

#### Heroku Deployment

1. **Prepare for Heroku**:
   ```bash
   # Procfile
   echo "web: uvicorn main:app --host 0.0.0.0 --port \$PORT" > Procfile
   
   # requirements.txt (add gunicorn)
   echo "gunicorn==20.1.0" >> requirements.txt
   ```

2. **Deploy to Heroku**:
   ```bash
   # Install Heroku CLI
   # Create Heroku app
   heroku create your-dex-fetcher
   
   # Set environment variables
   heroku config:set GRAPH_API_KEY=your_api_key
   
   # Deploy
   git add .
   git commit -m "Deploy to Heroku"
   git push heroku main
   ```

3. **Frontend on Netlify/Vercel**:
   ```bash
   # Update API_BASE_URL in frontend
   const API_BASE_URL = 'https://your-dex-fetcher.herokuapp.com'
   
   # Build and deploy
   npm run build
   # Upload dist/ to Netlify or deploy to Vercel
   ```

#### AWS EC2 Deployment

1. **Launch EC2 instance**:
   - Ubuntu 20.04 LTS
   - t3.micro or larger
   - Security group: HTTP (80), HTTPS (443), SSH (22)

2. **Connect and setup**:
   ```bash
   ssh -i your-key.pem ubuntu@your-ec2-ip
   
   # Follow traditional VPS setup steps above
   ```

3. **Use Elastic Load Balancer** for scaling:
   - Create Application Load Balancer
   - Target EC2 instances
   - Configure health checks on `/health`

#### DigitalOcean App Platform

1. **Create app.yaml**:
   ```yaml
   name: dex-fetcher
   services:
   - name: api
     source_dir: /
     github:
       repo: your-username/dex-fetcher
       branch: main
     run_command: uvicorn main:app --host 0.0.0.0 --port $PORT
     environment_slug: python
     instance_count: 1
     instance_size_slug: basic-xxs
     envs:
     - key: GRAPH_API_KEY
       value: your_api_key
   - name: web
     source_dir: /frontend
     github:
       repo: your-username/dex-fetcher
       branch: main
     build_command: npm run build
     environment_slug: node-js
     instance_count: 1
     instance_size_slug: basic-xxs
   ```

## Environment-Specific Configurations

### Development
```python
# Debug mode
DEBUG = True
CORS_ORIGINS = ["*"]
LOG_LEVEL = "DEBUG"
```

### Staging
```python
# Staging configuration
DEBUG = False
CORS_ORIGINS = ["https://staging.yourdomain.com"]
LOG_LEVEL = "INFO"
```

### Production
```python
# Production configuration
DEBUG = False
CORS_ORIGINS = ["https://yourdomain.com"]
LOG_LEVEL = "WARNING"
WORKERS = 4
```

## Security Considerations

### Backend Security

1. **Environment Variables**:
   ```bash
   # Never commit API keys
   export GRAPH_API_KEY=your_key
   export SECRET_KEY=your_secret
   ```

2. **Rate Limiting**:
   ```python
   from slowapi import Limiter, _rate_limit_exceeded_handler
   from slowapi.util import get_remote_address
   from slowapi.errors import RateLimitExceeded
   
   limiter = Limiter(key_func=get_remote_address)
   app.state.limiter = limiter
   app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
   
   @app.get("/prices")
   @limiter.limit("30/minute")
   async def get_prices(request: Request):
       # ... existing code
   ```

3. **Input Validation**:
   ```python
   from pydantic import BaseModel, validator
   
   class PoolConfig(BaseModel):
       dex_type: str
       address: str
       name: str
       quantity: float
       
       @validator('address')
       def validate_address(cls, v):
           if not v.startswith('0x') or len(v) != 42:
               raise ValueError('Invalid Ethereum address')
           return v.lower()
   ```

### Frontend Security

1. **Content Security Policy**:
   ```html
   <meta http-equiv="Content-Security-Policy" 
         content="default-src 'self'; 
                  script-src 'self'; 
                  style-src 'self' 'unsafe-inline'; 
                  connect-src 'self' https://your-api.com;">
   ```

2. **Environment Variables**:
   ```javascript
   // Use environment variables for sensitive config
   const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
   ```

## Monitoring and Logging

### Application Monitoring

1. **Health Checks**:
   ```python
   @app.get("/health")
   async def health_check():
       # Check database connections, external APIs, etc.
       return {
           "status": "healthy",
           "timestamp": time.time(),
           "version": "1.0.0"
       }
   ```

2. **Metrics Collection**:
   ```python
   import time
   from prometheus_client import Counter, Histogram, generate_latest
   
   REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests')
   REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP request latency')
   
   @app.middleware("http")
   async def add_process_time_header(request: Request, call_next):
       start_time = time.time()
       response = await call_next(request)
       process_time = time.time() - start_time
       REQUEST_LATENCY.observe(process_time)
       REQUEST_COUNT.inc()
       return response
   ```

### Log Management

1. **Structured Logging**:
   ```python
   import structlog
   
   logger = structlog.get_logger()
   
   logger.info("Pool data fetched", 
               pool_count=len(pools), 
               data_source="the_graph",
               block_number=block_number)
   ```

2. **Log Rotation**:
   ```python
   import logging.handlers
   
   handler = logging.handlers.RotatingFileHandler(
       'app.log', maxBytes=10000000, backupCount=5
   )
   logging.basicConfig(handlers=[handler], level=logging.INFO)
   ```

## Backup and Disaster Recovery

### Configuration Backup

```bash
# Backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
tar -czf backup_$DATE.tar.gz pooladdress.txt main.py frontend/src/

# Upload to S3
aws s3 cp backup_$DATE.tar.gz s3://your-backup-bucket/
```

### Database Backup (if added)

```bash
# PostgreSQL backup
pg_dump dex_fetcher > backup_$(date +%Y%m%d).sql

# MongoDB backup  
mongodump --db dex_fetcher --out backup_$(date +%Y%m%d)
```

## Performance Optimization

### Backend Optimization

1. **Connection Pooling**:
   ```python
   import httpx
   
   async with httpx.AsyncClient(
       limits=httpx.Limits(max_keepalive_connections=5, max_connections=10),
       timeout=httpx.Timeout(10.0)
   ) as client:
       # Reuse client across requests
   ```

2. **Caching**:
   ```python
   from functools import lru_cache
   import time
   
   @lru_cache(maxsize=128)
   def get_cached_eth_price(timestamp_bucket):
       # Cache ETH price for 5-minute buckets
       return fetch_eth_price()
   
   # Use with: get_cached_eth_price(int(time.time() // 300))
   ```

### Frontend Optimization

1. **Code Splitting**:
   ```javascript
   // Lazy load components
   const PriceCard = lazy(() => import('./components/PriceCard'))
   ```

2. **Memoization**:
   ```javascript
   const PriceCard = memo(({ poolName, priceData }) => {
       // Component only re-renders when props change
   })
   ```

## Scaling Considerations

### Horizontal Scaling

1. **Load Balancer Configuration**:
   ```nginx
   upstream dex_fetcher {
       server 127.0.0.1:8000;
       server 127.0.0.1:8001;
       server 127.0.0.1:8002;
   }
   
   location /api/ {
       proxy_pass http://dex_fetcher;
   }
   ```

2. **Redis for Shared State**:
   ```python
   import redis
   
   redis_client = redis.Redis(host='localhost', port=6379, db=0)
   
   # Cache responses
   cached_data = redis_client.get('prices')
   if cached_data:
       return json.loads(cached_data)
   ```

### Vertical Scaling

- Increase server resources (CPU, RAM)
- Optimize database queries
- Use faster storage (SSD)

## Troubleshooting Deployment

### Common Issues

1. **Port conflicts**:
   ```bash
   # Check what's using port 8000
   sudo lsof -i :8000
   sudo netstat -tulpn | grep :8000
   ```

2. **Permission issues**:
   ```bash
   # Fix file permissions
   sudo chown -R www-data:www-data /path/to/app
   sudo chmod +x /path/to/app/main.py
   ```

3. **Environment variables**:
   ```bash
   # Check environment
   printenv | grep GRAPH
   
   # Source environment file
   source .env
   ```

### Health Check Commands

```bash
# Backend health
curl http://localhost:8000/health

# Check logs
tail -f /var/log/dex-fetcher.log

# System resources
htop
df -h
free -m
```

## CI/CD Pipeline

### GitHub Actions

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    
    - name: Setup Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9
        
    - name: Install dependencies
      run: pip install -r requirements.txt
      
    - name: Run tests
      run: python -m pytest
      
    - name: Deploy to production
      run: |
        ssh user@server 'cd /app && git pull && systemctl restart dex-fetcher'
```

This deployment guide covers most common scenarios and platforms. Choose the approach that best fits your infrastructure and requirements.