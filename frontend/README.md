# Little Learners AI: Frontend

React + Vite + TypeScript lesson player for children under 10.

## Run
    npm install
    npm run dev      # http://localhost:5173
    npm run build

## Connect the backend
Copy `.env.example` to `.env` and set `VITE_API_URL=http://<server>:8000`.
Contract: `POST /api/lesson` with `{ "topic": string, "subject": string | null }` returns a Lesson JSON (see `src/types.ts`).
With no URL set, the app serves the 5 sample lessons in `src/samples.ts` after a short fake delay.

## Lesson blocks
`story`, `explainer`, `counting`, `numberline`, `flashcard`, `diagram`, `quiz`, `match`. Add a new block type in three places: `types.ts`, a component in `components/Blocks.tsx`, and the switch at the bottom of that file. The backend schema must list the same types.

## Notes
- Kokoro audio: the backend can add an `audio` URL to a `story` block. The Listen button plays it, and falls back to browser speech when it is missing.
- A `diagram` can use `image` (a URL or an asset path) instead of its emoji; label positions `x` and `y` are percentages of the image.
- Narration uses the browser's speech synthesis as a placeholder. Replace `speak()` in `Blocks.tsx` with Kokoro audio from the backend.
- Matching uses tap-to-match instead of dragging, which is easier for small children.
- No login, no analytics, nothing is stored.
