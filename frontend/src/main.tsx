import { Suspense, lazy } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

const Gallery = lazy(() => import("./gallery/Gallery"));
const showGallery = import.meta.env.DEV && new URLSearchParams(window.location.search).has("gallery");

createRoot(document.getElementById("root")!).render(
  showGallery ? (
    <Suspense fallback={<p className="gallery-loading">Loading gallery…</p>}>
      <Gallery />
    </Suspense>
  ) : (
    <App />
  ),
);
