import type { CodegenConfig } from "@graphql-codegen/cli";

const config: CodegenConfig = {
  schema: process.env.CODEGEN_SCHEMA_URL ?? "http://localhost:8080/graphql",
  documents: ["src/**/*.ts", "src/**/*.tsx"],
  generates: {
    "src/lib/gql/generated.ts": {
      plugins: ["typescript", "typescript-operations", "typed-document-node"],
      config: {
        avoidOptionals: { field: true },
        skipTypename: false,
        scalars: {
          DateTime: "string",
          Date: "string",
          JSON: "Record<string, unknown> | unknown[] | null",
        },
      },
    },
  },
};

export default config;
