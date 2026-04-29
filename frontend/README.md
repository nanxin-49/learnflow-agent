# Frontend (Next.js)

This is the LearnFlow Agent frontend scaffold.

## Stack

- Next.js App Router
- TypeScript
- Tailwind CSS
- TanStack Query
- Zustand
- shadcn/ui-style component structure

## Run locally

```bash
npm install
npm run dev
```

Quality checks:

```bash
npm run lint
npm run type-check
npm run build
```

The app starts at `http://localhost:3000`.

The frontend proxies backend requests through `/api/learnflow/*`.
Set `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`) in `.env` for local backend target.
