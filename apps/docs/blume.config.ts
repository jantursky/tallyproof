import { defineConfig } from "blume";

export default defineConfig({
  title: "Tallyproof",
  description:
    "Deterministic checks for data extracted from financial statements: pass, fail or unknown, with evidence.",
  logo: {
    image: { light: "/logo.svg", dark: "/logo-dark.svg", alt: "Tallyproof logo" },
  },
  github: { owner: "jantursky", repo: "tallyproof", dir: "apps/docs" },
  theme: {
    accent: { light: "#262626", dark: "#ededed" },
    background: { light: "#ffffff", dark: "#161616" },
    radius: "sm",
    mode: "system",
    fonts: { display: "inter", body: "inter" },
  },
  ai: { openInChat: false },
  seo: {
    // Search console ownership. The tags must stay, or verification lapses.
    metatags: {
      "google-site-verification": "P34Boxaj5G7j78bWflx1tyoRBMkodNqIJ6tMtGDKHLE",
      "msvalidate.01": "AF160BCB80265378A629E6DDC77BF40C",
    },
  },
  agents: {
    llmsTxt: {
      details:
        "Use Tallyproof to check data that a model extracted from a financial statement. It runs offline and calls no model. Every check answers pass, fail or unknown. Source and installation: https://github.com/jantursky/tallyproof",
    },
  },
});
