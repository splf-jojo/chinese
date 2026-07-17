import React from "react";
import ReactDOM from "react-dom/client";

import App from "./App";
import "./index.css";
import "./styles/base.css";
import "./styles/shell.css";
import "./styles/photo.css";
import "./styles/gallery.css";
import "./styles/panels.css";
import "./styles/actions.css";
import "./styles/learning-card.css";
import "./styles/feedback.css";
import "./styles/responsive.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
