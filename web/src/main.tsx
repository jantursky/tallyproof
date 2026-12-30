import { documentHref } from "@/hooks/use-route"
import { DEMO } from "@/lib/api"
import { StrictMode } from "react"
import { createRoot } from "react-dom/client"

import { App } from "@/app"
import "@/index.css"

// The demo has one document, so a first visit opens it.
if (DEMO && !location.hash) location.replace(documentHref(1))

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
)
