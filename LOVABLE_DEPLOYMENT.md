# AgriChain Frontend - Lovable Deployment

This branch contains **only the frontend code** (React/TypeScript) for the AgriChain project, optimized for deployment on **Lovable**.

## 📁 Directory Structure

```
prk-agrichain/          # React frontend application
├── src/                # Source code
├── public/             # Static assets
├── package.json        # Dependencies
├── vite.config.ts      # Vite build config
├── tailwind.config.ts  # Tailwind CSS config
└── ...                 # Other frontend config files
```

## 🚀 Deployment to Lovable

1. **Connect Repository**: Link this `frontend` branch to Lovable
2. **Build Command**: `npm run build`
3. **Output Directory**: `dist/`
4. **Install Command**: `npm install`
5. **Start Command**: `npm run dev` (for preview)

## 🔗 Backend Integration

- Backend API: Deployed separately on **Coolify** (from `backend` branch)
- API Base URL: Configure in environment variables
- Endpoints: Available on port 3000 (or your Coolify domain)

## 📝 Environment Variables

Create a `.env.local` file in `prk-agrichain/` if needed:
```
VITE_API_URL=https://your-backend-domain/api
```

## 💡 Notes

- This branch contains **frontend code only**
- For Python backend, see the `backend` branch
- Keep this branch lean and fast for Lovable deployments
