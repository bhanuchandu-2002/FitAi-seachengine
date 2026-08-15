# FitAI MVP Progress Checklist

Last updated: August 10, 2026

This document tracks implementation progress against the FitAI V2 PRD (Phase 1 / MVP).

## Phase 1 MVP Items

| Feature | Status | Notes |
|---------|--------|-------|
| User Authentication | Partial | Email/password JWT, forgot/reset password, email verification. Missing: social login |
| User Profiles | Partial | Core onboarding + preferred size + notifications in `/settings`. Missing: photo, DOB |
| Product Search | Partial | Catalog filters + SerpAPI web search + authenticated search history |
| Product Details | Done | Detail page with interactions, affiliate, AI insights, size rec, compare, alternatives |
| AI Recommendation Engine | Partial | V2 scoring + explainable reasons + alternatives + optional mock AI insights |
| AI Size Recommendation | Done (v1) | Rule-based size from height/weight/body type + preferred size override |
| Wishlist | Done | API + UI + V2 behavioral signal integration |
| Administration Dashboard | Partial | Stats, ingestion, affiliate breakdown, user management |
| Product Comparison | Done | Compare up to 3 catalog products at `/compare` with size rec when logged in |
| Search History | Done | Recent searches dropdown for logged-in users |
| Recently Viewed | Done | Backend API + section on products page for logged-in users |
| Outfit Builder | Partial | Backend persistence for logged-in users; localStorage fallback when logged out |
| Email Delivery | Partial | SMTP integration for password reset + verification; dev token fallback in DEBUG |

## Platform Modules

| Module | Status |
|--------|--------|
| M1 User Management | ~70% |
| M2 Commerce Intelligence | ~55% |
| M3 Decision Intelligence | ~75% |
| M4 Fit Intelligence | ~30% |
| M5 Style Intelligence | ~30% |
| M6 Digital Twin | Not started |
| M7 Motion Intelligence | Not started |
| M8 AI Closet | ~25% |
| M9 Marketplace Integration | ~20% |
| M10 AI Shopping Assistant | Not started |
| M11 Analytics Dashboard | ~10% |
| M12 Admin Portal | ~45% |

## API Endpoints

| Method | Path | Auth |
|--------|------|------|
| GET | `/api/v1/wishlist` | Required |
| POST | `/api/v1/wishlist/{product_id}` | Required |
| DELETE | `/api/v1/wishlist/{product_id}` | Required |
| GET | `/api/v1/wishlist/{product_id}/status` | Required |
| GET | `/api/v1/size-recommendation/{product_id}` | Required |
| GET | `/api/v1/admin/stats` | Admin |
| GET | `/api/v1/admin/users` | Admin |
| PATCH | `/api/v1/admin/users/{user_id}` | Admin |
| POST | `/api/v1/admin/ingestion/{mock,local,dummyjson}` | Admin |
| POST | `/api/v1/search-history` | Required |
| GET | `/api/v1/search-history` | Required |
| DELETE | `/api/v1/search-history` | Required |
| POST | `/api/v1/auth/forgot-password` | No |
| POST | `/api/v1/auth/reset-password` | No |
| POST | `/api/v1/auth/verify-email` | No |
| POST | `/api/v1/auth/resend-verification` | Required |
| GET | `/api/v1/outfits/me` | Required |
| PUT | `/api/v1/outfits/me` | Required |
| GET | `/api/v1/interactions/recently-viewed` | Required |

## Frontend Routes

| Route | Purpose |
|-------|---------|
| `/wishlist` | Saved products |
| `/admin` | Admin dashboard with user management |
| `/compare` | Side-by-side product comparison with size recommendations |
| `/forgot-password` | Request password reset |
| `/reset-password` | Set new password with token |
| `/verify-email` | Confirm email address |
| `/settings` | Profile, notifications, and verification |

## Setup Notes

### Admin access
Set `ADMIN_EMAIL=your@email.com` in `backend/.env`. Users who register with that email receive `is_admin=true`.

### SMTP email (production)
```env
FRONTEND_URL=http://localhost:3000
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=your@email.com
SMTP_PASSWORD=your-app-password
SMTP_USE_TLS=true
EMAIL_FROM=FitAI <noreply@example.com>
```

When SMTP is not configured, users are auto-verified and password reset tokens are returned in DEBUG mode only.

### Database migration
```bash
cd backend
alembic upgrade head
```

## Next Priorities

1. Real marketplace integrations
2. Social login (Google/Apple)
3. Full admin portal (product moderation, audit logs)
4. Price alert job using notification preferences
5. Email templates with HTML branding
