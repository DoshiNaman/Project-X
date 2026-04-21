# Payload CMS - PostgreSQL Admin Interface

This is a Payload CMS 3.0 instance configured to manage the PostgreSQL database used by the MCP server.

## Features

- Admin UI for database management
- CRUD operations on all tables
- User authentication and authorization
- GraphQL and REST APIs
- Type-safe TypeScript configuration

## Access

Once running, access the admin panel at:
- **Admin UI**: http://localhost:3001/admin
- **REST API**: http://localhost:3001/api
- **GraphQL API**: http://localhost:3001/api/graphql
- **GraphQL Playground**: http://localhost:3001/api/graphql-playground

## First Time Setup

1. Navigate to http://localhost:3001/admin
2. Create your first admin user account
3. Start managing your database tables

## Adding New Collections

To add new database tables (collections in Payload):

1. Create a new file in `src/collections/` (e.g., `Products.ts`)
2. Define your collection schema:

```typescript
import type { CollectionConfig } from 'payload'

export const Products: CollectionConfig = {
  slug: 'products',
  admin: {
    useAsTitle: 'name',
  },
  fields: [
    {
      name: 'name',
      type: 'text',
      required: true,
    },
    {
      name: 'description',
      type: 'textarea',
    },
    {
      name: 'price',
      type: 'number',
      required: true,
    },
  ],
}
```

3. Import and add it to `src/payload.config.ts`:

```typescript
import { Products } from './collections/Products'

export default buildConfig({
  collections: [Users, Products],
  // ... rest of config
})
```

4. Restart the container to apply changes

## Environment Variables

- `DATABASE_URI`: PostgreSQL connection string
- `PAYLOAD_SECRET`: Secret key for JWT encryption
- `NEXT_PUBLIC_SERVER_URL`: Public URL for the application

## Development

```bash
# Install dependencies
npm install

# Run in development mode
npm run dev

# Build for production
npm run build

# Start production server
npm start

# Generate TypeScript types
npm run generate:types
```

## Database Schema

Payload automatically creates and manages database tables based on your collection configurations. Each collection becomes a table in PostgreSQL with proper relationships, indexes, and constraints.

## Documentation

- [Payload CMS Docs](https://payloadcms.com/docs)
- [PostgreSQL Adapter](https://payloadcms.com/docs/database/postgres)
- [Collections](https://payloadcms.com/docs/configuration/collections)
