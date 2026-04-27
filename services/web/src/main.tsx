import React from "react";
import ReactDOM from "react-dom/client";
import "./app/global.css";
import { Providers } from "./app/providers";
import { AppRouter } from "./app/router";

const rootElement = document.getElementById("root");
if (!rootElement) throw new Error("Missing #root element");

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <Providers>
      <AppRouter />
    </Providers>
  </React.StrictMode>,
);
