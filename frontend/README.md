# QBO POS Frontend

Modern Next.js Point of Sale application for QuickBooks Online integration.

## Getting Started

1. Install dependencies:
```bash
npm install
```

2. Copy environment variables:
```bash
cp .env.local.example .env.local
```

3. Update `.env.local` with your BFF service URL:
```
NEXT_PUBLIC_BFF_URL=http://localhost:8000
NEXT_PUBLIC_DEFAULT_COMPANY_ID=demo-company-1
```

4. Run the development server:
```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Project Structure

- `app/` - Next.js App Router pages and layouts
- `components/` - React components
- `lib/` - Utilities, API clients, and stores
- `types/` - TypeScript type definitions

## Tech Stack

- Next.js 14+ (App Router)
- TypeScript
- Tailwind CSS
- Zustand (state management)
- React Query (server state)
- Axios (HTTP client)

