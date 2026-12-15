import { Suspense, lazy } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import { removeBootSplash } from "./components/WelcomeSplash";
import { initTheme } from "./lib/theme";
import "./styles.css";

initTheme();

const Gallery = lazy(() => import("./gallery/Gallery"));
const showGallery = import.meta.env.DEV && new URLSearchParams(window.location.search).has("gallery");

if (showGallery) removeBootSplash();

createRoot(document.getElementById("root")!).render(
  showGallery ? (
    <Suspense fallback={<p className="gallery-loading">Loading gallery…</p>}>
      <Gallery />
    </Suspense>
  ) : (
    <App />
  ),
);
