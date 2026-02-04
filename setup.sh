#!/bin/bash

echo "🚀 Playto Community Feed - Automated Setup"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    echo "Please install Python 3.10+ from https://python.org"
    exit 1
fi

# Check if Node is installed
if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js is not installed${NC}"
    echo "Please install Node.js 16+ from https://nodejs.org"
    exit 1
fi

echo -e "${GREEN}✓ Python found:${NC} $(python3 --version)"
echo -e "${GREEN}✓ Node found:${NC} $(node --version)"
echo ""

# Backend Setup
echo -e "${YELLOW}📦 Setting up Backend...${NC}"
cd backend

echo "  → Installing Python dependencies..."
pip install -r requirements.txt -q

echo "  → Creating database migrations..."
python3 manage.py makemigrations feed

echo "  → Running migrations (creating db.sqlite3)..."
python3 manage.py migrate

echo "  → Seeding database with sample data..."
python3 manage.py seed_db

echo -e "${GREEN}  ✓ Backend setup complete!${NC}"
echo ""

# Frontend Setup
echo -e "${YELLOW}📦 Setting up Frontend...${NC}"
cd ../frontend

echo "  → Installing Node dependencies (this may take a minute)..."
npm install --silent

echo -e "${GREEN}  ✓ Frontend setup complete!${NC}"
echo ""

# Success message
echo -e "${GREEN}=========================================="
echo "✅ Setup Complete! You're ready to go!"
echo "==========================================${NC}"
echo ""
echo "🎯 Next Steps:"
echo ""
echo "1. Start Backend (Terminal 1):"
echo "   cd backend"
echo "   python3 manage.py runserver"
echo ""
echo "2. Start Frontend (Terminal 2):"
echo "   cd frontend"
echo "   npm start"
echo ""
echo "3. Open your browser:"
echo "   http://localhost:3000"
echo ""
echo "📝 Test Accounts:"
echo "   Usernames: alice, bob, charlie, diana, eve, frank, grace, henry"
echo "   Password: password123 (for all)"
echo ""
echo "🎉 Have fun exploring the Playto Community!"
echo ""
