# Vercel Deployment Guide

## 🚀 Quick Deploy

### Prerequisites
1. **Vercel Account**: Sign up at [vercel.com](https://vercel.com)
2. **Trained Model**: Upload `trained_model.pkl` to a publicly accessible URL (CDN, S3, etc.)
3. **Vercel CLI** (optional): `npm i -g vercel`

---

## 📋 Deployment Steps

### Option 1: Deploy via Vercel Dashboard (Recommended)
1. **Connect GitHub Repository**
   - Go to [vercel.com/new](https://vercel.com/new)
   - Import your GitHub repository
   - Select the repository containing this project

2. **Configure Project**
   - Framework Preset: **Other**
   - Root Directory: `.` (or your project folder)
   - Build Command: Leave empty
   - Output Directory: Leave empty

3. **Add Environment Variables**
   Required:
   ```
   MODEL_URL = https://your-cdn.com/path/to/trained_model.pkl
   SECRET_KEY = your-random-secret-key-here
   DEBUG = False
   ```
   
   Optional:
   ```
   LOG_LEVEL = INFO
   AVG_OPERATIONAL_SPEED_KMH = 40
   ```

4. **Deploy**
   - Click "Deploy"
   - Wait for build to complete (~2-3 minutes)

---

### Option 2: Deploy via CLI
```bash
# Install Vercel CLI
npm i -g vercel

# Login to Vercel
vercel login

# Deploy
cd /path/to/PdM
vercel

# For production deployment
vercel --prod
```

---

## ⚙️ Environment Variables Setup

### In Vercel Dashboard:
1. Go to your project → Settings → Environment Variables
2. Add the following:

| Variable | Value | Required |
|----------|-------|----------|
| `MODEL_URL` | https://your-model-url.com/trained_model.pkl | ✅ Yes |
| `SECRET_KEY` | Random secure string (32+ chars) | ✅ Yes |
| `DEBUG` | False | ✅ Yes |
| `LOG_LEVEL` | INFO | ⚪ Optional |

### Generate Secret Key:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## 📦 Model Hosting Options

### Option 1: GitHub Releases (Free, Simple)
```bash
# Create a release and upload trained_model.pkl
# Use the raw file URL as MODEL_URL
# Example: https://github.com/user/repo/releases/download/v1.0/trained_model.pkl
```

### Option 2: Cloudinary (Free tier available)
```bash
# Upload to Cloudinary
# Use the direct file URL as MODEL_URL
```

### Option 3: AWS S3 / Google Cloud Storage
```bash
# Upload to S3 bucket with public read access
# Use the public URL as MODEL_URL
```

### Option 4: Vercel Blob Storage
```bash
npm i -g @vercel/blob
vercel blob upload trained_model.pkl
# Use the returned URL as MODEL_URL
```

---

## 🔍 Verify Deployment

### 1. Check Health Endpoint
```bash
curl https://your-app.vercel.app/health
```

Expected response:
```json
{
  "status": "healthy",
  "model_loaded": true,
  "timestamp": "2024-11-07T..."
}
```

### 2. Test Prediction
Visit: `https://your-app.vercel.app/`

### 3. Check Logs
```bash
vercel logs your-app.vercel.app
```

---

## ⚠️ Common Issues & Fixes

### Issue 1: Model Not Loading
**Error**: `Model file not found` or `model_loaded: false`

**Solution**:
- Verify `MODEL_URL` environment variable is set correctly
- Check the URL is publicly accessible: `curl -I $MODEL_URL`
- Ensure URL returns HTTP 200

### Issue 2: Function Timeout
**Error**: `Function execution timed out`

**Solution**:
- Model file is too large (>10MB)
- Use Vercel Pro plan for 60s timeout
- Or optimize model size with `joblib.dump(model, 'model.pkl', compress=3)`

### Issue 3: Database Not Persisting
**Behavior**: Predictions disappear between requests

**Solution**:
- This is expected on Vercel (ephemeral /tmp storage)
- Use external database (PostgreSQL, MongoDB, etc.)
- Or accept session-based storage for demos

### Issue 4: Static Files Not Loading
**Error**: 404 on CSS/JS files

**Solution**:
- Static files are auto-served from `/static` directory
- Clear browser cache: Ctrl+Shift+R
- Check Vercel deployment logs for errors

---

## 🎯 Performance Optimization

### 1. Reduce Cold Start Time
```python
# Already implemented in app.py:
# - Conditional pandas/numpy imports
# - Lazy model loading
# - Streamlined logging
```

### 2. Enable Caching
Add to `vercel.json`:
```json
{
  "headers": [
    {
      "source": "/static/(.*)",
      "headers": [
        {
          "key": "Cache-Control",
          "value": "public, max-age=31536000, immutable"
        }
      ]
    }
  ]
}
```

### 3. Monitor Performance
```bash
# View function metrics
vercel inspect your-deployment-url
```

---

## 📊 Post-Deployment

### Custom Domain Setup
1. Go to Project Settings → Domains
2. Add your domain: `pdm.yourdomain.com`
3. Configure DNS as instructed

### Analytics Integration
- Built-in Vercel Analytics available
- Or use Google Analytics in templates

### Database Upgrade (Optional)
For production, replace SQLite with:
- **Vercel Postgres** (recommended)
- **PlanetScale** (MySQL)
- **MongoDB Atlas**

Update `config.py`:
```python
DB_URL = os.getenv('DATABASE_URL')  # Vercel Postgres
```

---

## 🔐 Security Checklist

- ✅ Set `DEBUG=False` in production
- ✅ Use strong `SECRET_KEY` (32+ characters)
- ✅ Enable HTTPS only (Vercel default)
- ✅ Restrict API rate limits (if needed)
- ✅ Sanitize user inputs (already implemented)

---

## 📞 Support

### Issues?
1. Check Vercel deployment logs: `vercel logs`
2. Review function errors in Vercel dashboard
3. Test locally first: `python app.py`

### Resources
- [Vercel Python Documentation](https://vercel.com/docs/functions/serverless-functions/runtimes/python)
- [Flask on Vercel Guide](https://vercel.com/guides/using-flask-with-vercel)
- [Environment Variables](https://vercel.com/docs/concepts/projects/environment-variables)

---

## ✅ Deployment Checklist

Before deploying:
- [ ] Trained model uploaded to CDN/cloud storage
- [ ] MODEL_URL environment variable configured
- [ ] SECRET_KEY set to secure random value
- [ ] DEBUG set to False
- [ ] Local testing completed: `python app.py`
- [ ] All Python files compile: `python -m py_compile *.py`
- [ ] requirements.txt has no duplicates
- [ ] vercel.json is valid JSON

After deploying:
- [ ] Health check returns `model_loaded: true`
- [ ] Homepage loads correctly
- [ ] Predictions work
- [ ] No errors in Vercel logs
- [ ] Custom domain configured (optional)

---

**🎉 Your app is now live on Vercel!**
