#!/bin/sh

# Script to create the first admin user via API
# Usage: ./create-first-user.sh <email> <password> <name>

EMAIL=${1:-"admin@example.com"}
PASSWORD=${2:-"admin123"}
NAME=${3:-"Admin User"}

echo "Creating first user..."
echo "Email: $EMAIL"
echo "Name: $NAME"

curl -X POST http://localhost:3001/api/users/first-register \
  -H "Content-Type: application/json" \
  -d "{
    \"email\": \"$EMAIL\",
    \"password\": \"$PASSWORD\",
    \"name\": \"$NAME\"
  }"

echo "\n\nUser created! You can now login at http://localhost:3001/admin/login"
echo "Email: $EMAIL"
echo "Password: $PASSWORD"
