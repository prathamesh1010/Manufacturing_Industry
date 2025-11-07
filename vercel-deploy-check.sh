#!/bin/bash
# Pre-deployment checklist for Vercel

echo "🚀 Vercel Pre-Deployment Checklist"
echo "===================================="
echo ""

# Check Python files compile
echo "✓ Checking Python syntax..."
python -m py_compile app.py config.py modules/*.py api/index.py 2>/dev/null && echo "  ✓ All Python files valid" || echo "  ✗ Syntax errors found"

# Check required files exist
echo ""
echo "✓ Checking required files..."
[ -f "vercel.json" ] && echo "  ✓ vercel.json exists" || echo "  ✗ vercel.json missing"
[ -f "requirements.txt" ] && echo "  ✓ requirements.txt exists" || echo "  ✗ requirements.txt missing"
[ -f "api/index.py" ] && echo "  ✓ api/index.py exists" || echo "  ✗ api/index.py missing"
[ -f ".vercelignore" ] && echo "  ✓ .vercelignore exists" || echo "  ✗ .vercelignore missing"
[ -f ".env.example" ] && echo "  ✓ .env.example exists" || echo "  ✗ .env.example missing"

# Check for large files
echo ""
echo "✓ Checking for large files (>5MB)..."
find . -type f -size +5M -not -path "./.git/*" -not -path "./__pycache__/*" | head -5

echo ""
echo "📋 Next Steps:"
echo "=============="
echo "1. Set MODEL_URL environment variable in Vercel dashboard"
echo "2. Upload your trained_model.pkl to a CDN or cloud storage"
echo "3. Run: vercel --prod"
echo ""
echo "Environment Variables to Set in Vercel:"
echo "  - MODEL_URL=https://your-cdn.com/trained_model.pkl"
echo "  - SECRET_KEY=your-production-secret-key"
echo "  - DEBUG=False"
echo ""
