# Vercel Deployment Guide

## Prerequisites

1. **Vercel Account**: Sign up at [vercel.com](https://vercel.com)
2. **Vercel CLI**: Install globally with `npm install -g vercel`
3. **Model File**: You need the `trained_model.pkl` file hosted online

## Deployment Steps

### Step 1: Host the Model File

The model file (~63MB) needs to be hosted online because:
- Vercel has a 50MB serverless function limit
- The model is excluded from deployment via `.vercelignore`

**Options to host the model:**
1. **GitHub Releases**: Upload `trained_model.pkl` as a release asset
2. **Cloud Storage**: Use AWS S3, Google Cloud Storage, or similar
3. **CDN**: Any CDN that supports binary files

**Example with GitHub:**
```bash
# After uploading to GitHub releases, get the download URL
# Example: https://github.com/username/repo/releases/download/v1.0/trained_model.pkl
```

### Step 2: Set Environment Variables

In Vercel Dashboard → Settings → Environment Variables:

```
MODEL_URL=https://github.com/username/repo/releases/download/v1.0/trained_model.pkl
```

Or use Vercel CLI:
```bash
vercel env add MODEL_URL
# Enter the URL when prompted
```

### Step 3: Deploy

**Option A: Using Vercel CLI**
```bash
vercel --prod
```

**Option B: Using Git Integration**
1. Push your code to GitHub/GitLab/Bitbucket
2. Connect repository in Vercel Dashboard
3. Vercel will auto-deploy on every push

### Step 4: Verify Deployment

1. Visit your deployment URL (e.g., `https://your-project.vercel.app`)
2. Check the logs in Vercel Dashboard → Functions
3. The app should automatically download the model on first request

## Configuration Files

### vercel.json
```json
{
  "version": 2,
  "builds": [
    {
      "src": "app.py",
      "use": "@vercel/python"
    }
  ],
  "routes": [
    {
      "src": "/(.*)",
      "dest": "/"
    }
  ]
}
```

### .vercelignore
Excludes large files and build artifacts from deployment:
```
trained_model.pkl
*.pkl
predictions.db
*.db
logs/
__pycache__/
*.log
*.tmp
```

## How It Works

### Automatic Model Download
- On Vercel, the model is detected as missing
- If `MODEL_URL` is set, the app downloads it to `/tmp/trained_model.pkl`
- Subsequent requests use the cached model (until container dies)

### Database & Logging
- Database: Created in `/tmp/predictions.db` (ephemeral, reset on cold starts)
- Logs: Streamed to Vercel logs, not saved to files

## Important Notes

⚠️ **Data Persistence**: SQLite database in `/tmp` is ephemeral. For persistent data, consider:
- External database (PostgreSQL, MongoDB, etc.)
- Vercel KV or other managed data stores

⚠️ **Cold Starts**: First request after inactivity downloads model (~2-5 seconds)

⚠️ **Model Download**: Only happens if `MODEL_URL` is set. Without it, predictions won't work.

## Troubleshooting

### "Model file not found"
- Check `MODEL_URL` environment variable is set correctly
- Verify the URL is publicly accessible
- Check Vercel logs for download errors

### "Database locked" or SQLite errors
- SQLite in `/tmp` is shared across instances
- This can cause conflicts on Vercel
- Consider using external database for production

### Routes returning 404
- Verify `vercel.json` routes configuration
- Check that Flask routes match expected paths
- Review Vercel deployment logs

### Build timeouts
- Vercel has build timeout limits
- Large dependencies may cause issues
- Check build logs for specific errors

## Local Testing

Test Vercel compatibility locally:

```python
# Set Vercel environment
import os
os.environ['VERCEL'] = '1'
os.environ['VERCEL_ENV'] = 'production'

# Import app
from app import app, pm_api

# Should detect Vercel environment and configure accordingly
print(f"Model loaded: {pm_api.is_loaded}")
print(f"Routes: {len(app.url_map._rules)}")
```

## Production Recommendations

1. **Use External Database**: SQLite doesn't work well in serverless
   - Recommended: PostgreSQL (Vercel Postgres, Supabase, etc.)
   - Update database initialization in `modules/*.py`

2. **Optimize Cold Starts**:
   - Use Vercel Pro for faster cold starts
   - Consider keeping one instance warm with periodic requests

3. **Monitor Usage**:
   - Vercel has usage limits on free tier
   - Monitor function invocations and bandwidth

4. **Security**:
   - Use environment variables for secrets
   - Set `SECRET_KEY` in Vercel dashboard
   - Never commit secrets to git

