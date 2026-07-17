import { Images } from "lucide-react";

import type { AppView } from "../types";


type AppNavProps = {
  activeView: AppView;
  onGalleryClick: () => void;
};


export function AppNav({ activeView, onGalleryClick }: AppNavProps) {
  return (
    <aside className="left-sidebar">
      <button
        className={`nav-button ${activeView === "gallery" ? "is-active" : ""}`}
        type="button"
        title="Галерея"
        onClick={onGalleryClick}
      >
        <Images size={18} aria-hidden="true" />
        <span>Галерея</span>
      </button>
    </aside>
  );
}
