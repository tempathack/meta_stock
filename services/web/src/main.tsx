import React from "react";
import ReactDOM from "react-dom/client";
import { Providers } from "./app/providers";

const rootElement = document.getElementById("root");
if (!rootElement) throw new Error("Missing #root element");

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <Providers>
      <h1 style={{ padding: 24, fontFamily: "system-ui" }}>stock-platform-web</h1>
    </Providers>
  </React.StrictMode>,
);
