import { createSystem, defaultConfig, defineConfig } from "@chakra-ui/react";

const config = defineConfig({
  theme: {
    tokens: {
      colors: {
        up: { 500: { value: "#2BB673" } },
        down: { 500: { value: "#E5484D" } },
        neutral: { 500: { value: "#94A1AD" } },
      },
    },
    semanticTokens: {
      colors: {
        statusLive: { value: "{colors.up.500}" },
        statusIdle: { value: "{colors.neutral.500}" },
        statusReconnecting: { value: "#F5A524" },
        statusDisconnected: { value: "{colors.down.500}" },
      },
    },
  },
});

export const system = createSystem(defaultConfig, config);
