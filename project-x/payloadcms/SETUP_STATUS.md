# Payload CMS Setup Status

## ⚠️ CURRENT ISSUE: Admin UI Compatibility

Payload CMS 3.x has compatibility issues with the admin UI in Docker environments. The admin UI requires React 19 RC, but this causes module resolution errors.

## ✅ WORKING SOLUTION: Use REST API + External Admin Tools

While the admin UI has issues, the REST API works perfectly! You can manage your database using:

### Option 1: REST API (Recommended)
Use curl, Postman, or any HTTP client to interact with your data.

**Create First User:**
```bash
curl -X POST http://localhost:3001/api/users/first-register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "your-secure-password",
    "name": "Admin User"
  }'
```

**Login to get JWT token:**
```bash
curl -X POST http://localhost:3001/api/users/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "your-secure-password"
  }'
```

**Use the token for authenticated requests:**
```bash
curl -X GET http://localhost:3001/api/users \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### Option 2: GraphQL API
- Endpoint: `http://localhost:3001/api/graphql`
- Use GraphQL Playground or any GraphQL client

### Option 3: Direct PostgreSQL Access
Use the MCP server or any PostgreSQL client to query tables directly:
```bash
docker exec -it postgres-db psql -U postgres -d testdb
```

---

## Creating Collections (Tables)

You can still create database tables by defining collections in code:

1. Create a new collection file in `src/collections/`:

```typescript
// src/collections/Products.ts
import type { CollectionConfig } from 'payload'

export const Products: CollectionConfig = {
  slug: 'products',
  fields: [
    { name: 'name', type: 'text', required: true },
    { name: 'price', type: 'number', required: true },
    { name: 'description', type: 'textarea' },
    { name: 'inStock', type: 'checkbox', defaultValue: true },
  ],
}
```

2. Add to `src/payload.config.ts`:

```typescript
import { Products } from './collections/Products'

export default buildConfig({
  collections: [Users, Products],
  // ... rest of config
})
```

3. Restart the container:
```bash
docker-compose restart payloadcms
```

The table will be automatically created in PostgreSQL!

---

## API Endpoints for Your Collections

Once you create a collection, these endpoints are automatically available:

#### REST API
- List all: `GET http://localhost:3001/api/products`
- Get one: `GET http://localhost:3001/api/products/:id`
- Create: `POST http://localhost:3001/api/products`
- Update: `PATCH http://localhost:3001/api/products/:id`
- Delete: `DELETE http://localhost:3001/api/products/:id`

#### GraphQL
```graphql
query {
  Products {
    docs {
      id
      name
      price
      description
    }
  }
}

mutation {
  createProduct(data: { name: "Test Product", price: 99.99 }) {
    id
    name
  }
}
```

---

## Alternative: Use pgAdmin or DBeaver

Since Payload CMS admin UI has issues, you can use external database management tools:

1. **pgAdmin** - Web-based PostgreSQL admin
2. **DBeaver** - Universal database tool
3. **TablePlus** - Modern database GUI

Connect using:
- Host: `localhost`
- Port: `5432`
- Database: `testdb`
- User: `postgres`
- Password: `postgres`

---

## Technical Details

**What's Working:**
- PostgreSQL database connection ✅
- Database schema synchronization ✅
- REST API endpoints ✅
- GraphQL API ✅
- Automatic table creation from collections ✅
- JWT authentication ✅

**What's Not Working:**
- Admin UI (React/Next.js compatibility issues) ❌

**Root Cause:**
Payload CMS 3.x was built for React 19, but React 19 + Next.js 15 have module resolution issues in Docker. Downgrading to React 18 + Next.js 14 causes compiler-runtime errors.

---

## Recommended Workflow

1. Define your collections in code (`src/collections/`)
2. Restart container to create tables
3. Use REST API or GraphQL to manage data
4. Use pgAdmin/DBeaver for direct database access
5. Build your own custom admin UI if needed

This approach gives you full control and avoids the admin UI issues entirely!

---

## Support

- Check logs: `docker-compose logs payloadcms`
- Payload CMS Docs: https://payloadcms.com/docs
- REST API Docs: https://payloadcms.com/docs/rest-api
- GraphQL Docs: https://payloadcms.com/docs/graphql
