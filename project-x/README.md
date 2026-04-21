# LibreChat + PostgreSQL MCP Server

A complete chat application setup combining LibreChat (an open-source ChatGPT alternative) with a PostgreSQL Model Context Protocol (MCP) server for database interactions.

## Core Features

### LibreChat
- Multi-model AI chat interface supporting OpenAI, Anthropic, Google, and custom endpoints
- Conversation management with search capabilities (Meilisearch)
- RAG (Retrieval-Augmented Generation) support with vector database
- File uploads and image generation
- User authentication with multiple OAuth providers
- Shared conversation links
- Assistants API support

### PostgreSQL MCP Server
- Read-only PostgreSQL database access via MCP protocol
- Health checking and connection monitoring
- Schema inspection and table metadata retrieval
- Safe query execution with validation
- Comprehensive logging with structured output
- FastMCP-based implementation with async support

### Payload CMS
- Visual admin interface for PostgreSQL database management
- Full CRUD operations on database tables
- Type-safe schema definitions with TypeScript
- GraphQL and REST APIs auto-generated from schemas
- User authentication and role-based access control
- Rich text editor and media management

## Prerequisites

- Docker and Docker Compose
- At least 4GB of available RAM
- Ports 3080, 3001, 5432, and 8001 available

## Quick Start

1. Clone the repository and navigate to the project directory

2. Copy the environment file and configure your settings:
```bash
cp .env.example .env
```

3. Configure LibreChat environment:
```bash
cp librechat/.env.example librechat/.env
```

4. Edit `.env` and set your configuration:
```env
# LibreChat port (default: 3080)
LIBRECHAT_PORT=3080

# PostgreSQL database credentials
MCP_POSTGRES_DB=testdb
MCP_POSTGRES_USER=postgres
MCP_POSTGRES_PASSWORD=postgres
MCP_POSTGRES_PORT=5432

# MCP Server port
MCP_SERVER_PORT=8001

# Payload CMS port
PAYLOAD_CMS_PORT=3001

# Payload secret (change in production!)
PAYLOAD_SECRET=your-secret-key-change-in-production
```

5. Edit `librechat/.env` and add your API keys:
```env
# Required: Add your AI provider API keys
OPENROUTER_API_KEY=your_openrouter_key
```

6. Start all services:
```bash
docker-compose up -d
```

7. Access the applications:
   - LibreChat: `http://localhost:3080`
   - Payload CMS Admin: `http://localhost:3001/admin`

## Service Architecture

The stack includes the following services:

- **LibreChat** (port 3080): Main chat interface
- **Payload CMS** (port 3001): Database admin interface with CRUD operations
- **MongoDB**: Conversation and user data storage
- **Meilisearch**: Search indexing for conversations
- **PostgreSQL (vectordb)**: Vector embeddings for RAG
- **RAG API**: Retrieval-Augmented Generation service
- **PostgreSQL (postgres-db)**: Shared database for MCP server and Payload CMS (port 5432)
- **MCP Server**: PostgreSQL read-only access via MCP protocol (port 8001)

## MCP Server Tools

The PostgreSQL MCP server provides four main tools:

1. **health_check**: Verify database connection and get server info
2. **describe_schema**: Get complete database schema with all tables
3. **inspect_table**: Get detailed information about a specific table
4. **execute_query**: Run read-only SQL queries safely

## Payload CMS Usage

Payload CMS provides a visual interface for managing your PostgreSQL database:

### First Time Setup
1. Navigate to `http://localhost:3001/admin`
2. Create your first admin user account
3. Start creating collections (database tables) and managing data

### Creating Database Tables
Collections in Payload CMS become tables in PostgreSQL. To add a new table:

1. Create a new file in `payloadcms/src/collections/` (e.g., `Products.ts`)
2. Define your schema with fields, validation, and relationships
3. Import it in `payloadcms/src/payload.config.ts`
4. Restart the Payload CMS container: `docker-compose restart payloadcms`

Example collection:
```typescript
import type { CollectionConfig } from 'payload'

export const Products: CollectionConfig = {
  slug: 'products',
  fields: [
    { name: 'name', type: 'text', required: true },
    { name: 'price', type: 'number', required: true },
    { name: 'description', type: 'textarea' },
  ],
}
```

### API Access
- **REST API**: `http://localhost:3001/api/products`
- **GraphQL**: `http://localhost:3001/api/graphql`
- **GraphQL Playground**: `http://localhost:3001/api/graphql-playground`

See `payloadcms/README.md` for detailed documentation.

## Configuration

### Environment Variables

Key configuration options in `.env`:

```env
# LibreChat Configuration
LIBRECHAT_PORT=3080

# MCP PostgreSQL Database
MCP_POSTGRES_DB=testdb
MCP_POSTGRES_USER=postgres
MCP_POSTGRES_PASSWORD=postgres
MCP_POSTGRES_PORT=5432

# MCP Server Settings
MCP_SERVER_PORT=8001
POSTGRES_SSL_MODE=prefer
OPERATION_TIMEOUT=30

# Payload CMS Settings
PAYLOAD_CMS_PORT=3001
PAYLOAD_SECRET=your-secret-key-change-in-production
```

### LibreChat Configuration

Edit `librechat/.env` to configure:

- AI provider API keys (OpenAI, Anthropic, Google, etc.)
- Authentication methods (email, OAuth providers)
- Search and RAG settings
- File upload and storage options
- UI customization

See `librechat/.env.example` for all available options.

### Custom LibreChat Settings

Edit `librechat/librechat.yaml` to configure:

- Custom AI endpoints
- Model parameters and defaults
- Tool and plugin settings
- Advanced features

## Data Persistence

Data is persisted in the following locations:

- `librechat/data-node/`: MongoDB data
- `librechat/meili_data_v1.12/`: Meilisearch indexes
- `librechat/uploads/`: Uploaded files
- `librechat/logs/`: Application logs
- `mcpserver/logs/`: MCP server logs
- `payloadcms/media/`: Uploaded media files (if configured)
- Docker volumes: `vectordb-data`, `postgres-data`, `payloadcms-node-modules`, `payloadcms-next`

## Managing Services

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f librechat-api
docker-compose logs -f postgres-mcp-server
docker-compose logs -f payloadcms

# Stop all services
docker-compose down

# Stop and remove all data
docker-compose down -v
```

## Health Checks

Check service health:

```bash
# LibreChat
curl http://localhost:3080

# Payload CMS
curl http://localhost:3001/admin

# MCP Server (requires Python socket check)
docker-compose ps postgres-mcp-server
```

## Troubleshooting

### LibreChat won't start
- Check that all required API keys are set in `librechat/.env`
- Ensure MongoDB and Meilisearch are running: `docker-compose ps`
- Check logs: `docker-compose logs librechat-api`

### MCP Server connection issues
- Verify PostgreSQL is running: `docker-compose ps postgres-db`
- Check MCP server logs: `docker-compose logs postgres-mcp-server`
- Ensure database credentials match in `.env`

### Port conflicts
- Change ports in `.env` if defaults are in use
- Restart services after changing ports

### Payload CMS issues
- First startup takes time as npm installs dependencies
- Check logs: `docker-compose logs payloadcms`
- Ensure PostgreSQL is healthy before Payload starts
- If admin UI doesn't load, wait for build to complete (check logs)

### Permission issues
- Check UID/GID settings in `librechat/.env` (default: 1000:1000)
- Ensure data directories have correct permissions

## Development

### MCP Server Development

The MCP server is built with:
- FastMCP for MCP protocol implementation
- asyncpg for PostgreSQL async operations
- structlog for structured logging
- Pydantic for data validation

To modify the MCP server:
1. Edit files in `mcpserver/`
2. Rebuild: `docker-compose build postgres-mcp-server`
3. Restart: `docker-compose restart postgres-mcp-server`

### Payload CMS Development

Payload CMS is built with:
- Next.js 15 for the application framework
- Payload CMS 3.0 for content management
- Drizzle ORM for database operations
- TypeScript for type safety

To modify Payload CMS:
1. Edit files in `payloadcms/src/`
2. Changes are hot-reloaded in development mode
3. Add new collections in `payloadcms/src/collections/`
4. Restart to apply config changes: `docker-compose restart payloadcms`

## Security Notes

- Change default passwords in production
- Use strong JWT secrets in `librechat/.env`
- Generate a secure PAYLOAD_SECRET for production
- Enable SSL/TLS for PostgreSQL in production
- Restrict network access to services
- The MCP server enforces read-only queries for safety
- Payload CMS has full read-write access - configure user roles appropriately

## License

This project combines multiple open-source components. Check individual component licenses:
- LibreChat: MIT License
- Payload CMS: MIT License
- PostgreSQL: PostgreSQL License
- Other components: See respective repositories

## Support

- LibreChat Documentation: https://www.librechat.ai/docs
- LibreChat GitHub: https://github.com/danny-avila/LibreChat
- Payload CMS Documentation: https://payloadcms.com/docs
- Payload CMS GitHub: https://github.com/payloadcms/payload
- MCP Protocol: https://modelcontextprotocol.io

## Contributing

Contributions are welcome! Please ensure:
- Code follows existing patterns
- Changes are tested with Docker Compose
- Documentation is updated
