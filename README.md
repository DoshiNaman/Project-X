# Unified Docker Setup for LibreChat + MCP Server

This docker-compose setup runs both LibreChat and the MCP Server together in a single unified environment.

## Services Included

### LibreChat Stack:
- **librechat-api**: Main LibreChat application (port 3080)
- **mongodb**: Database for LibreChat
- **meilisearch**: Search engine for LibreChat
- **vectordb**: PostgreSQL with pgvector for RAG
- **rag_api**: RAG API service

### MCP Server Stack:
- **postgres-mcp-server**: MCP server application (port 8001)
- **postgres-db**: PostgreSQL database for MCP server (port 5432)

## Quick Start

1. **Copy environment file:**
   ```bash
   cp .env.example .env
   ```

2. **Edit the .env file** with your configuration (especially passwords and API keys)

3. **Make sure LibreChat .env is configured:**
   ```bash
   cd librechat
   cp .env.example .env
   # Edit librechat/.env with your API keys and settings
   cd ..
   ```

4. **Start all services:**
   ```bash
   docker-compose up -d
   ```

5. **View logs:**
   ```bash
   # All services
   docker-compose logs -f
   
   # Specific service
   docker-compose logs -f librechat-api
   docker-compose logs -f postgres-mcp-server
   ```

6. **Stop all services:**
   ```bash
   docker-compose down
   ```

## Access Points

- **LibreChat UI**: http://localhost:3080
- **MCP Server**: http://localhost:8001
- **PostgreSQL (MCP)**: localhost:5432

## Important Notes

- LibreChat configuration is in `librechat/.env`
- Root `.env` file controls ports and basic settings
- All data is persisted in volumes and local directories
- The MCP server is accessible from LibreChat via `http://postgres-mcp-server:8000` (internal network)
- From your host machine, access MCP server at `http://localhost:8001`

## Updating Services

```bash
# Pull latest images
docker-compose pull

# Rebuild MCP server if you made code changes
docker-compose build postgres-mcp-server

# Restart services
docker-compose up -d
```

## Troubleshooting

- Check logs: `docker-compose logs -f [service-name]`
- Restart a service: `docker-compose restart [service-name]`
- Remove all data and start fresh: `docker-compose down -v` (WARNING: deletes all data)
